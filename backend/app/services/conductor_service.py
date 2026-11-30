"""UC-04 Gestionar conductores y vencimiento de licencias (RN-02, RU-GER-11)."""
from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ConflictError
from app.core.timeutils import hoy
from app.models import Conductor, Usuario, Viaje
from app.models.enums import VIAJE_ACTIVO, AccionAuditoria, EstadoConductor, Rol
from app.repositories.base import get_or_404, ilike, paginate
from app.schemas.conductor import ConductorCreate, ConductorUpdate
from app.services.auditoria_service import auditar, snapshot

MOD = "conductores"


def _viajes_activos(db: Session, ids: list[int]) -> dict[int, int]:
    if not ids:
        return {}
    rows = db.execute(select(Viaje.conductor_id, Viaje.id).where(
        Viaje.conductor_id.in_(ids), Viaje.estado.in_(VIAJE_ACTIVO))).all()
    return {cid: vid for cid, vid in rows}


def enriquecer(db: Session, conductores: list[Conductor]) -> list[dict]:
    """Agrega vigencia de licencia y disponibilidad calculadas."""
    from app.services import parametro_service
    activos = _viajes_activos(db, [c.id for c in conductores])
    hoy_ = hoy()
    dias_alerta = parametro_service.obtener_int(db, "DIAS_ALERTA_LICENCIA")
    out = []
    for c in conductores:
        d = {k: getattr(c, k) for k in ("id", "usuario_id", "nombre_completo", "ci",
                                        "telefono", "direccion", "licencia_numero", "licencia_categoria",
                                        "licencia_vencimiento", "estado", "sueldo_base", "comision_porcentaje")}
        vigente = c.licencia_vencimiento >= hoy_
        d["licencia_vigente"] = vigente
        d["dias_para_vencer_licencia"] = (c.licencia_vencimiento - hoy_).days
        d["viaje_activo_id"] = activos.get(c.id)
        if c.estado == EstadoConductor.INACTIVO:
            disp = "INACTIVO"
        elif not vigente:
            disp = "LICENCIA_VENCIDA"  # UC-04 E1: "Licencia Vencida / No Autorizado"
        elif c.id in activos:
            disp = "ASIGNADO"
        elif (c.licencia_vencimiento - hoy_).days <= dias_alerta:
            disp = "POR_VENCER"  # RU-CHO-04
        elif c.estado == EstadoConductor.DESCANSO:
            disp = "DESCANSO"
        else:
            disp = "LIBRE"
        d["disponibilidad"] = disp
        out.append(d)
    return out


def listar(ctx, *, q, estado, solo_disponibles, licencia_por_vencer_dias, page, page_size,
           disponibilidad: str | None = None) -> dict:
    stmt = select(Conductor).order_by(Conductor.id)
    if q:
        stmt = stmt.where(or_(Conductor.nombre_completo.ilike(ilike(q)), Conductor.ci.ilike(ilike(q))))
    if estado:
        stmt = stmt.where(Conductor.estado == estado)
    if solo_disponibles:
        ocupado = exists().where(Viaje.conductor_id == Conductor.id, Viaje.estado.in_(VIAJE_ACTIVO))
        stmt = stmt.where(Conductor.estado == EstadoConductor.ACTIVO, Conductor.licencia_vencimiento >= hoy(), ~ocupado)
    if licencia_por_vencer_dias is not None:
        from datetime import timedelta
        stmt = stmt.where(Conductor.licencia_vencimiento <= hoy() + timedelta(days=licencia_por_vencer_dias))
    if disponibilidad:  # filtro por estado calculado (Vigente / En viaje / Por vencer / Vencida)
        todos = [d for d in enriquecer(ctx.db, list(ctx.db.execute(stmt).scalars())) if d["disponibilidad"] == disponibilidad]
        ini = (max(page, 1) - 1) * page_size
        return {"items": todos[ini:ini + page_size], "total": len(todos), "page": page, "page_size": page_size}
    res = paginate(ctx.db, stmt, page, page_size)
    res["items"] = enriquecer(ctx.db, res["items"])
    return res


def resumen(ctx) -> dict:
    """Tarjetas superiores de UC-04."""
    todos = enriquecer(ctx.db, list(ctx.db.execute(select(Conductor).where(
        Conductor.estado != EstadoConductor.INACTIVO)).scalars()))
    cuenta = lambda d: sum(1 for x in todos if x["disponibilidad"] == d)  # noqa: E731
    return {"total": len(todos), "habilitados": cuenta("LIBRE"), "por_vencer": cuenta("POR_VENCER"),
            "bloqueados": cuenta("LICENCIA_VENCIDA"), "en_viaje": cuenta("ASIGNADO")}


def obtener(ctx, conductor_id: int) -> dict:
    return enriquecer(ctx.db, [get_or_404(ctx.db, Conductor, conductor_id, "Conductor")])[0]


def _validar_usuario(db: Session, usuario_id: int | None, conductor_id: int | None = None) -> None:
    if usuario_id is None:
        return
    u = get_or_404(db, Usuario, usuario_id, "Usuario")
    if u.rol != Rol.CHOFER:
        raise BusinessRuleError("Solo se puede vincular un usuario con rol CHOFER")
    stmt = select(Conductor.id).where(Conductor.usuario_id == usuario_id)
    if conductor_id:
        stmt = stmt.where(Conductor.id != conductor_id)
    if db.execute(stmt).first():
        raise ConflictError("Ese usuario ya está vinculado a otro conductor")


def crear(ctx, data: ConductorCreate) -> Conductor:
    if ctx.db.execute(select(Conductor.id).where(Conductor.ci == data.ci.strip().upper())).first():
        raise ConflictError("Ya existe un conductor con esa cédula de identidad")
    if data.licencia_vencimiento <= hoy():
        raise BusinessRuleError("La licencia está vencida; no se puede habilitar al conductor", code="RN-02")
    _validar_usuario(ctx.db, data.usuario_id)
    c = Conductor(**data.model_dump(), estado=EstadoConductor.ACTIVO)
    c.ci = c.ci.strip().upper()
    c.nombre_completo = " ".join(c.nombre_completo.split())
    ctx.db.add(c)
    ctx.db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="conductor", entidad_id=c.id, despues=snapshot(c),
            descripcion=f"Conductor {c.nombre_completo}")
    return c


def actualizar(ctx, conductor_id: int, data: ConductorUpdate) -> Conductor:
    c = get_or_404(ctx.db, Conductor, conductor_id, "Conductor")
    cambios = data.model_dump(exclude_unset=True)
    if cambios.get("ci") and ctx.db.execute(select(Conductor.id).where(
            Conductor.ci == cambios["ci"].strip().upper(), Conductor.id != c.id)).first():
        raise ConflictError("Ya existe un conductor con esa cédula de identidad")
    if "usuario_id" in cambios:
        _validar_usuario(ctx.db, cambios["usuario_id"], c.id)
    if cambios.get("estado") == EstadoConductor.INACTIVO and _viajes_activos(ctx.db, [c.id]):
        raise BusinessRuleError("El conductor tiene un viaje activo asignado")
    antes = snapshot(c)
    for k, v in cambios.items():
        setattr(c, k, v)
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="conductor", entidad_id=c.id, antes=antes,
            despues=snapshot(c))
    return c
