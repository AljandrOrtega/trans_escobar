"""UC-03 Gestionar catálogo de flota + evaluación de componentes (base de UC-19)."""
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import BusinessRuleError, ConflictError
from app.core.timeutils import hoy
from app.models import (
    ComponenteVehiculo,
    LecturaOdometro,
    OrdenTrabajo,
    Vehiculo,
    Viaje,
)
from app.models.enums import (
    VIAJE_ACTIVO,
    AccionAuditoria,
    EstadoOrdenTrabajo,
    EstadoVehiculo,
    TipoComponente,
    TipoVehiculo,
)
from app.repositories.base import get_or_404, ilike, paginate
from app.schemas.flota import (
    ComponenteIn,
    ComponenteUpdate,
    VehiculoCreate,
    VehiculoUpdate,
)
from app.services import parametro_service
from app.services.auditoria_service import auditar, snapshot

MOD = "flota"

# Componentes que se crean automáticamente al registrar una unidad (editables luego)
COMPONENTES_DEFAULT: dict[TipoVehiculo, list[tuple[TipoComponente, str, int]]] = {
    TipoVehiculo.TRACTOCAMION: [
        (TipoComponente.ACEITE_MOTOR, "Aceite de motor", 10_000),
        (TipoComponente.FILTRO_ACEITE, "Filtro de aceite", 10_000),
        (TipoComponente.FILTRO_AIRE, "Filtro de aire", 20_000),
        (TipoComponente.FILTRO_COMBUSTIBLE, "Filtro de combustible", 20_000),
        (TipoComponente.FRENOS, "Frenos", 50_000),
        (TipoComponente.NEUMATICOS, "Neumáticos", 80_000),
    ],
    TipoVehiculo.VOLQUETA: [
        (TipoComponente.ACEITE_MOTOR, "Aceite de motor", 10_000),
        (TipoComponente.FILTRO_ACEITE, "Filtro de aceite", 10_000),
        (TipoComponente.FILTRO_AIRE, "Filtro de aire", 20_000),
        (TipoComponente.SISTEMA_HIDRAULICO, "Sistema hidráulico", 40_000),
        (TipoComponente.FRENOS, "Frenos", 50_000),
        (TipoComponente.NEUMATICOS, "Neumáticos", 80_000),
    ],
    TipoVehiculo.SEMIRREMOLQUE: [
        (TipoComponente.FRENOS, "Frenos", 60_000),
        (TipoComponente.NEUMATICOS, "Neumáticos", 80_000),
    ],
}


# ---------- Evaluación de componentes ----------
def evaluar_componente(c: ComponenteVehiculo, odometro: int, umbral_pct: int) -> dict:
    uso = c.km_uso(odometro)
    pct = round(uso * 100 / c.intervalo_km, 1) if c.intervalo_km else 0.0
    nivel = "VENCIDO" if uso >= c.intervalo_km else ("PROXIMO" if pct >= umbral_pct else "OK")
    return {"km_uso": uso, "km_restantes": c.intervalo_km - uso, "porcentaje_uso": pct, "nivel_alerta": nivel}


def componentes_evaluados(db: Session, v: Vehiculo) -> list[dict]:
    umbral = parametro_service.obtener_int(db, "PORCENTAJE_ALERTA_MANTENIMIENTO")
    out = []
    for c in v.componentes:
        if not c.activo:
            continue
        data = {k: getattr(c, k) for k in ("id", "tipo", "nombre", "intervalo_km", "odometro_ultimo_cambio",
                                           "fecha_ultimo_cambio", "activo")}
        data.update(evaluar_componente(c, v.odometro_actual, umbral))
        out.append(data)
    return out


def requiere_mantenimiento(v: Vehiculo) -> bool:
    """RN-04: algún componente activo cumplió su ciclo de km."""
    return any(c.activo and c.km_uso(v.odometro_actual) >= c.intervalo_km for c in v.componentes)


def estado_tras_liberar(db: Session, v: Vehiculo) -> EstadoVehiculo:
    """Estado al que vuelve una unidad al terminar un viaje o salir de taller."""
    if requiere_mantenimiento(v):
        return EstadoVehiculo.MANTENIMIENTO_PENDIENTE
    ot_abierta = db.execute(select(OrdenTrabajo.id).where(
        OrdenTrabajo.vehiculo_id == v.id, OrdenTrabajo.estado == EstadoOrdenTrabajo.ABIERTA)).first()
    return EstadoVehiculo.EN_TALLER if ot_abierta else EstadoVehiculo.DISPONIBLE


def detalle(db: Session, v: Vehiculo) -> dict:
    data = {k: getattr(v, k) for k in ("id", "placa", "tipo", "marca", "modelo", "anio", "color",
                                       "capacidad_toneladas", "odometro_actual", "estado", "soat_vencimiento",
                                       "inspeccion_tecnica_vencimiento", "observaciones", "activo")}
    data["componentes"] = componentes_evaluados(db, v)
    data["alerta_mantenimiento"] = any(c["nivel_alerta"] != "OK" for c in data["componentes"])
    return data


# ---------- CRUD ----------
def listar(ctx, *, q, tipo, estado, activo, solo_disponibles, page, page_size) -> dict:
    stmt = select(Vehiculo).order_by(Vehiculo.id)  # orden de registro, como en el diseño
    if q:
        stmt = stmt.where(or_(Vehiculo.placa.ilike(ilike(q)), Vehiculo.marca.ilike(ilike(q)),
                              Vehiculo.modelo.ilike(ilike(q))))
    if tipo:
        stmt = stmt.where(Vehiculo.tipo == tipo)
    if estado:
        stmt = stmt.where(Vehiculo.estado == estado)
    if activo is not None:
        stmt = stmt.where(Vehiculo.activo == activo)
    if solo_disponibles:
        stmt = stmt.where(Vehiculo.activo.is_(True), Vehiculo.estado == EstadoVehiculo.DISPONIBLE)
    return paginate(ctx.db, stmt, page, page_size)


def resumen(ctx) -> dict:
    """Tarjetas superiores del catálogo de flota."""
    conteo = dict(ctx.db.execute(select(Vehiculo.estado, func.count()).where(Vehiculo.activo.is_(True))
                                 .group_by(Vehiculo.estado)).all())
    return {"total": sum(conteo.values()),
            "disponibles": conteo.get(EstadoVehiculo.DISPONIBLE, 0),
            "en_viaje": conteo.get(EstadoVehiculo.EN_VIAJE, 0),
            "en_taller": conteo.get(EstadoVehiculo.EN_TALLER, 0) + conteo.get(EstadoVehiculo.MANTENIMIENTO_PENDIENTE, 0),
            "fuera_de_servicio": conteo.get(EstadoVehiculo.FUERA_DE_SERVICIO, 0)}


def obtener(db: Session, vehiculo_id: int) -> Vehiculo:
    v = db.execute(select(Vehiculo).options(selectinload(Vehiculo.componentes))
                   .where(Vehiculo.id == vehiculo_id)).scalar_one_or_none()
    if v is None:
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Vehículo no encontrado")
    return v


def _validar_placa_unica(db: Session, placa: str, excluir_id: int | None = None) -> None:
    # "4582-TKR" y "4582TKR" se consideran la misma placa (RN-03)
    stmt = select(Vehiculo.id).where(func.replace(func.upper(Vehiculo.placa), "-", "") == placa.upper().replace("-", ""))
    if excluir_id:
        stmt = stmt.where(Vehiculo.id != excluir_id)
    if db.execute(stmt).first():
        raise ConflictError(f"La placa {placa} ya existe en la flota vehicular", code="RN-03")


def crear(ctx, data: VehiculoCreate) -> Vehiculo:
    _validar_placa_unica(ctx.db, data.placa)
    v = Vehiculo(**data.model_dump(exclude={"componentes"}), activo=True)
    comps = data.componentes or [ComponenteIn(tipo=t, nombre=n, intervalo_km=km)
                                 for t, n, km in COMPONENTES_DEFAULT.get(data.tipo, [])]
    for c in comps:
        v.componentes.append(ComponenteVehiculo(
            tipo=c.tipo, nombre=c.nombre, intervalo_km=c.intervalo_km,
            odometro_ultimo_cambio=c.odometro_ultimo_cambio if c.odometro_ultimo_cambio is not None else v.odometro_actual,
            fecha_ultimo_cambio=c.fecha_ultimo_cambio or hoy(), activo=True))
    ctx.db.add(v)
    ctx.db.flush()
    if requiere_mantenimiento(v) and v.estado == EstadoVehiculo.DISPONIBLE:
        v.estado = EstadoVehiculo.MANTENIMIENTO_PENDIENTE
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="vehiculo", entidad_id=v.id, despues=snapshot(v),
            descripcion=f"Registro de unidad {v.placa}")
    return v


def actualizar(ctx, vehiculo_id: int, data: VehiculoUpdate) -> Vehiculo:
    v = obtener(ctx.db, vehiculo_id)
    cambios = data.model_dump(exclude_unset=True)
    if "placa" in cambios and cambios["placa"]:
        _validar_placa_unica(ctx.db, cambios["placa"], excluir_id=v.id)
    if cambios.get("activo") is False and v.estado == EstadoVehiculo.EN_VIAJE:
        raise BusinessRuleError("No se puede dar de baja una unidad que está en viaje")
    antes = snapshot(v)
    for k, val in cambios.items():
        setattr(v, k, val)
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="vehiculo", entidad_id=v.id, antes=antes,
            despues=snapshot(v))
    return v


def cambiar_estado(ctx, vehiculo_id: int, estado: EstadoVehiculo, motivo: str | None) -> Vehiculo:
    """UC-03 alt. A: cambio manual (p. ej. mantención técnica externa)."""
    v = obtener(ctx.db, vehiculo_id)
    if estado == EstadoVehiculo.EN_VIAJE:
        raise BusinessRuleError("El estado 'En viaje' se asigna automáticamente al programar un despacho")
    activo = ctx.db.execute(select(Viaje.id).where(
        or_(Viaje.tractocamion_id == v.id, Viaje.semirremolque_id == v.id), Viaje.estado.in_(VIAJE_ACTIVO))).first()
    if activo:
        raise BusinessRuleError("La unidad tiene un viaje activo; finalice o anule el viaje primero", code="RN-01")
    if estado == EstadoVehiculo.DISPONIBLE and requiere_mantenimiento(v):
        raise BusinessRuleError("La unidad cumplió su ciclo de kilometraje y debe pasar por mantenimiento preventivo",
                                code="RN-04")
    antes = snapshot(v)
    v.estado = estado
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="vehiculo", entidad_id=v.id, antes=antes,
            despues=snapshot(v), descripcion=f"Cambio de estado: {motivo or ''}".strip())
    return v


def agregar_componente(ctx, vehiculo_id: int, data: ComponenteIn) -> ComponenteVehiculo:
    v = obtener(ctx.db, vehiculo_id)
    if any(c.nombre.lower() == data.nombre.lower() for c in v.componentes):
        raise ConflictError("La unidad ya tiene un componente con ese nombre")
    c = ComponenteVehiculo(vehiculo_id=v.id, tipo=data.tipo, nombre=data.nombre, intervalo_km=data.intervalo_km,
                           odometro_ultimo_cambio=data.odometro_ultimo_cambio if data.odometro_ultimo_cambio is not None
                           else v.odometro_actual, fecha_ultimo_cambio=data.fecha_ultimo_cambio or hoy())
    ctx.db.add(c)
    ctx.db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="componente", entidad_id=c.id, despues=snapshot(c))
    return c


def actualizar_componente(ctx, vehiculo_id: int, componente_id: int, data: ComponenteUpdate) -> ComponenteVehiculo:
    c = get_or_404(ctx.db, ComponenteVehiculo, componente_id, "Componente")
    if c.vehiculo_id != vehiculo_id:
        raise BusinessRuleError("El componente no pertenece a la unidad indicada")
    antes = snapshot(c)
    for k, val in data.model_dump(exclude_unset=True).items():
        setattr(c, k, val)
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="componente", entidad_id=c.id, antes=antes,
            despues=snapshot(c))
    return c


def historial_lecturas(ctx, vehiculo_id: int, page: int, page_size: int) -> dict:
    get_or_404(ctx.db, Vehiculo, vehiculo_id, "Vehículo")
    stmt = select(LecturaOdometro).where(LecturaOdometro.vehiculo_id == vehiculo_id).order_by(
        LecturaOdometro.fecha_hora.desc(), LecturaOdometro.id.desc())
    return paginate(ctx.db, stmt, page, page_size)
