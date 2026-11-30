"""UC-05 Clientes, catálogos (productos/rutas), UC-25 Tarifas, UC-13 Tipo de cambio."""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import BusinessRuleError, ConflictError
from app.core.timeutils import hoy
from app.models import Cliente, Producto, Ruta, Tarifa, TipoCambio
from app.models.enums import AccionAuditoria, Moneda
from app.repositories.base import get_or_404, ilike, paginate
from app.schemas.comercial import (
    ClienteAltaComercialIn,
    ClienteCreate,
    ClienteUpdate,
    ProductoIn,
    RutaIn,
    TarifaAjusteIn,
    TarifaCreate,
    TipoCambioIn,
)
from app.services.auditoria_service import auditar, snapshot


# ---------------- Clientes ----------------
def _vigente(stmt, fecha: date | None = None):
    h = fecha or hoy()
    return stmt.where(Tarifa.activo.is_(True), Tarifa.vigente_desde <= h,
                      or_(Tarifa.vigente_hasta.is_(None), Tarifa.vigente_hasta >= h))


def listar_clientes(ctx, *, q, activo, page, page_size, producto_id: int | None = None,
                    con_tarifa: bool = False) -> dict:
    stmt = select(Cliente).order_by(Cliente.id)
    if q:
        stmt = stmt.where(or_(Cliente.razon_social.ilike(ilike(q)), Cliente.nit.ilike(ilike(q))))
    if activo is not None:
        stmt = stmt.where(Cliente.activo == activo)
    if producto_id:  # filtro "Grano"
        stmt = stmt.where(Cliente.id.in_(_vigente(select(Tarifa.cliente_id).where(Tarifa.producto_id == producto_id))))
    res = paginate(ctx.db, stmt, page, page_size)
    if con_tarifa:
        res["items"] = _con_tarifa_principal(ctx.db, res["items"], producto_id)
    return res


def _con_tarifa_principal(db: Session, clientes: list[Cliente], producto_id: int | None) -> list[dict]:
    ids = [c.id for c in clientes]
    tarifas: dict[int, list[Tarifa]] = {}
    if ids:
        stmt = _vigente(_tarifas_stmt().where(Tarifa.cliente_id.in_(ids)))
        # la más reciente primero; las específicas de ruta antes que las generales
        for t in db.execute(stmt.order_by(Tarifa.vigente_desde.desc(), Tarifa.ruta_id.is_(None), Tarifa.id.desc())).scalars().unique():
            tarifas.setdefault(t.cliente_id, []).append(t)
    out = []
    for c in clientes:
        d = {k: getattr(c, k) for k in ("id", "razon_social", "nit", "telefono", "direccion", "contacto_nombre",
                                        "contacto_email", "activo")}
        ts = tarifas.get(c.id, [])
        principal = next((t for t in ts if not producto_id or t.producto_id == producto_id), None)
        d["tarifas_vigentes"] = len(ts)
        d["tarifa_principal"] = principal and {
            "tarifa_id": principal.id, "producto_id": principal.producto_id, "producto_nombre": principal.producto.nombre,
            "precio_tonelada": principal.precio_tonelada, "moneda": principal.moneda,
            "ruta_nombre": principal.ruta.nombre if principal.ruta else None,
            "ruta_origen": principal.ruta.origen if principal.ruta else None,
            "ruta_destino": principal.ruta.destino if principal.ruta else None}
        out.append(d)
    return out


def resumen_clientes(ctx) -> dict:
    from app.models import Liquidacion, Viaje
    db = ctx.db
    activos = db.execute(select(func.count()).select_from(Cliente).where(Cliente.activo.is_(True))).scalar_one()
    utilidad = (select(Viaje.cliente_id).join(Liquidacion, Liquidacion.viaje_id == Viaje.id)
                .group_by(Viaje.cliente_id).having(func.sum(Liquidacion.utilidad_viaje) > 0))
    rentables = db.execute(select(func.count()).select_from(utilidad.subquery())).scalar_one()
    vig = _vigente(select(Tarifa.id, Tarifa.producto_id).join(Cliente, Cliente.id == Tarifa.cliente_id)
                   .where(Cliente.activo.is_(True))).subquery()
    tarifas = db.execute(select(func.count()).select_from(vig)).scalar_one()
    granos = db.execute(select(func.count(func.distinct(vig.c.producto_id)))).scalar_one()
    return {"activos": activos, "rentables": rentables, "granos_con_tarifa": granos, "tarifas_vigentes": tarifas}


def ruta_por_texto(ctx, origen: str, destino: str) -> Ruta:
    """Busca la ruta origen→destino (sin distinguir mayúsculas); si no existe la crea."""
    origen, destino = " ".join(origen.split()), " ".join(destino.split())
    r = ctx.db.execute(select(Ruta).where(func.lower(Ruta.origen) == origen.lower(),
                                          func.lower(Ruta.destino) == destino.lower())).scalar_one_or_none()
    if r:
        if not r.activo:
            r.activo = True
        return r
    return guardar_ruta(ctx, RutaIn(origen=origen, destino=destino))


def alta_comercial(ctx, data: ClienteAltaComercialIn) -> dict:
    """'Crear Cliente y Tarifa': cliente + ruta (si es nueva) + tarifa vigente, en una sola transacción."""
    get_or_404(ctx.db, Producto, data.producto_id, "Tipo de grano")
    cliente = crear_cliente(ctx, ClienteCreate(**data.model_dump(include=set(ClienteCreate.model_fields))))
    ruta = ruta_por_texto(ctx, data.origen, data.destino)
    crear_tarifa(ctx, TarifaCreate(cliente_id=cliente.id, producto_id=data.producto_id, ruta_id=ruta.id,
                                   precio_tonelada=data.precio_tonelada, moneda=data.moneda,
                                   vigente_desde=data.vigente_desde))
    return _con_tarifa_principal(ctx.db, [cliente], None)[0]


def _nit_unico(db: Session, nit: str, excluir_id: int | None = None) -> None:
    stmt = select(Cliente.id).where(Cliente.nit == nit)
    if excluir_id:
        stmt = stmt.where(Cliente.id != excluir_id)
    if db.execute(stmt).first():
        raise ConflictError("El NIT ingresado ya está registrado", code="NIT_DUPLICADO")


def crear_cliente(ctx, data: ClienteCreate) -> Cliente:
    _nit_unico(ctx.db, data.nit)
    c = Cliente(**data.model_dump(), activo=True)
    ctx.db.add(c)
    ctx.db.flush()
    auditar(ctx, "clientes", AccionAuditoria.CREAR, entidad="cliente", entidad_id=c.id, despues=snapshot(c))
    return c


def actualizar_cliente(ctx, cliente_id: int, data: ClienteUpdate) -> Cliente:
    c = get_or_404(ctx.db, Cliente, cliente_id, "Cliente")
    cambios = data.model_dump(exclude_unset=True)
    if cambios.get("nit"):
        _nit_unico(ctx.db, cambios["nit"], c.id)
    antes = snapshot(c)
    for k, v in cambios.items():
        setattr(c, k, v)
    auditar(ctx, "clientes", AccionAuditoria.MODIFICAR, entidad="cliente", entidad_id=c.id, antes=antes,
            despues=snapshot(c))
    return c


# ---------------- Productos y rutas ----------------
def listar_productos(db: Session, activo: bool | None) -> list[Producto]:
    stmt = select(Producto).order_by(Producto.nombre)
    if activo is not None:
        stmt = stmt.where(Producto.activo == activo)
    return list(db.execute(stmt).scalars())


def guardar_producto(ctx, data: ProductoIn, producto_id: int | None = None) -> Producto:
    dup = select(Producto.id).where(func.lower(Producto.nombre) == data.nombre.strip().lower())
    if producto_id:
        dup = dup.where(Producto.id != producto_id)
    if ctx.db.execute(dup).first():
        raise ConflictError("Ya existe un producto con ese nombre")
    if producto_id:
        p = get_or_404(ctx.db, Producto, producto_id, "Producto")
        p.nombre, p.activo = data.nombre.strip(), data.activo
    else:
        p = Producto(nombre=data.nombre.strip(), activo=data.activo)
        ctx.db.add(p)
    ctx.db.flush()
    auditar(ctx, "catalogos", AccionAuditoria.MODIFICAR if producto_id else AccionAuditoria.CREAR,
            entidad="producto", entidad_id=p.id, despues=snapshot(p))
    return p


def listar_rutas(db: Session, activo: bool | None, q: str | None = None) -> list[Ruta]:
    stmt = select(Ruta).order_by(Ruta.origen, Ruta.destino)
    if activo is not None:
        stmt = stmt.where(Ruta.activo == activo)
    if q:
        stmt = stmt.where(or_(Ruta.origen.ilike(ilike(q)), Ruta.destino.ilike(ilike(q))))
    return list(db.execute(stmt).scalars())


def guardar_ruta(ctx, data: RutaIn, ruta_id: int | None = None) -> Ruta:
    origen, destino = data.origen.strip(), data.destino.strip()
    if origen.lower() == destino.lower():
        raise BusinessRuleError("El origen y el destino no pueden ser iguales")
    dup = select(Ruta.id).where(func.lower(Ruta.origen) == origen.lower(), func.lower(Ruta.destino) == destino.lower())
    if ruta_id:
        dup = dup.where(Ruta.id != ruta_id)
    if ctx.db.execute(dup).first():
        raise ConflictError("La ruta ya existe")
    if ruta_id:
        r = get_or_404(ctx.db, Ruta, ruta_id, "Ruta")
        r.origen, r.destino, r.distancia_km, r.activo = origen, destino, data.distancia_km, data.activo
    else:
        r = Ruta(origen=origen, destino=destino, distancia_km=data.distancia_km, activo=data.activo)
        ctx.db.add(r)
    ctx.db.flush()
    auditar(ctx, "catalogos", AccionAuditoria.MODIFICAR if ruta_id else AccionAuditoria.CREAR,
            entidad="ruta", entidad_id=r.id, despues=snapshot(r))
    return r


# ---------------- Tarifas (UC-25) ----------------
def _tarifas_stmt():
    return select(Tarifa).options(joinedload(Tarifa.cliente), joinedload(Tarifa.producto), joinedload(Tarifa.ruta))


def listar_tarifas(ctx, *, cliente_id, producto_id, ruta_id, solo_vigentes, page, page_size) -> dict:
    stmt = _tarifas_stmt().order_by(Tarifa.cliente_id, Tarifa.producto_id, Tarifa.vigente_desde.desc())
    if cliente_id:
        stmt = stmt.where(Tarifa.cliente_id == cliente_id)
    if producto_id:
        stmt = stmt.where(Tarifa.producto_id == producto_id)
    if ruta_id:
        stmt = stmt.where(Tarifa.ruta_id == ruta_id)
    if solo_vigentes:
        h = hoy()
        stmt = stmt.where(Tarifa.activo.is_(True), Tarifa.vigente_desde <= h,
                          or_(Tarifa.vigente_hasta.is_(None), Tarifa.vigente_hasta >= h))
    return paginate(ctx.db, stmt, page, page_size)


def _misma_combinacion(stmt, cliente_id, producto_id, ruta_id):
    stmt = stmt.where(Tarifa.cliente_id == cliente_id, Tarifa.producto_id == producto_id, Tarifa.activo.is_(True))
    return stmt.where(Tarifa.ruta_id.is_(None) if ruta_id is None else Tarifa.ruta_id == ruta_id)


def crear_tarifa(ctx, data: TarifaCreate) -> Tarifa:
    cliente = get_or_404(ctx.db, Cliente, data.cliente_id, "Cliente")
    if not cliente.activo:
        raise BusinessRuleError("El cliente está inactivo")
    get_or_404(ctx.db, Producto, data.producto_id, "Producto")
    if data.ruta_id:
        get_or_404(ctx.db, Ruta, data.ruta_id, "Ruta")
    conflicto = _misma_combinacion(select(Tarifa.id), data.cliente_id, data.producto_id, data.ruta_id).where(
        or_(Tarifa.vigente_hasta.is_(None), Tarifa.vigente_hasta >= data.vigente_desde))
    if ctx.db.execute(conflicto).first():
        raise ConflictError("Ya existe una tarifa activa para esa combinación cliente/producto/ruta; use 'Ajustar tarifa'",
                            code="TARIFA_DUPLICADA")
    t = Tarifa(**data.model_dump(), activo=True)
    ctx.db.add(t)
    ctx.db.flush()
    auditar(ctx, "tarifas", AccionAuditoria.CREAR, entidad="tarifa", entidad_id=t.id, despues=snapshot(t))
    return get_or_404(ctx.db, Tarifa, t.id)


def ajustar_tarifa(ctx, tarifa_id: int, data: TarifaAjusteIn) -> Tarifa:
    """UC-25 alt. A: cierra la vigencia de la tarifa actual y crea la nueva (conserva historial)."""
    actual = get_or_404(ctx.db, Tarifa, tarifa_id, "Tarifa", for_update=True)
    if not actual.activo:
        raise BusinessRuleError("La tarifa está desactivada")
    if data.vigente_desde <= actual.vigente_desde:
        raise BusinessRuleError("La nueva vigencia debe ser posterior a la vigencia de la tarifa actual")
    if actual.vigente_hasta and actual.vigente_hasta < data.vigente_desde:
        raise BusinessRuleError("La tarifa ya no está vigente en esa fecha; registre una nueva tarifa")
    antes = snapshot(actual)
    actual.vigente_hasta = data.vigente_desde - timedelta(days=1)
    nueva = Tarifa(cliente_id=actual.cliente_id, producto_id=actual.producto_id, ruta_id=actual.ruta_id,
                   precio_tonelada=data.precio_tonelada, moneda=actual.moneda, vigente_desde=data.vigente_desde,
                   activo=True)
    ctx.db.add(nueva)
    ctx.db.flush()
    auditar(ctx, "tarifas", AccionAuditoria.MODIFICAR, entidad="tarifa", entidad_id=actual.id, antes=antes,
            despues=snapshot(actual), descripcion=f"Ajuste de tarifa → nueva tarifa #{nueva.id}")
    return get_or_404(ctx.db, Tarifa, nueva.id)


def desactivar_tarifa(ctx, tarifa_id: int) -> Tarifa:
    t = get_or_404(ctx.db, Tarifa, tarifa_id, "Tarifa")
    t.activo = False
    auditar(ctx, "tarifas", AccionAuditoria.ELIMINAR, entidad="tarifa", entidad_id=t.id, descripcion="Desactivación")
    return t


def resolver_tarifa(db: Session, cliente_id: int, producto_id: int, ruta_id: int, fecha: date) -> Tarifa | None:
    """UC-12: primero la tarifa específica de la ruta (alt. A), si no la general del cliente/producto."""
    base = select(Tarifa).where(Tarifa.vigente_desde <= fecha,
                                or_(Tarifa.vigente_hasta.is_(None), Tarifa.vigente_hasta >= fecha))
    for r in (ruta_id, None):
        t = db.execute(_misma_combinacion(base, cliente_id, producto_id, r)
                       .order_by(Tarifa.vigente_desde.desc()).limit(1)).scalar_one_or_none()
        if t:
            return t
    return None


# ---------------- Tipo de cambio (UC-13) ----------------
def registrar_tipo_cambio(ctx, data: TipoCambioIn) -> TipoCambio:
    if data.moneda == Moneda.BOB:
        raise BusinessRuleError("El tipo de cambio se registra para monedas extranjeras")
    tc = TipoCambio(moneda=data.moneda, valor=data.valor, fecha_vigencia=data.fecha_vigencia or hoy(),
                    registrado_por_id=ctx.usuario.id)
    ctx.db.add(tc)
    ctx.db.flush()
    auditar(ctx, "divisas", AccionAuditoria.CREAR, entidad="tipo_cambio", entidad_id=tc.id, despues=snapshot(tc))
    return tc


def tipo_cambio_vigente(db: Session, moneda: Moneda, fecha: date | None = None) -> TipoCambio | None:
    if moneda == Moneda.BOB:
        return None
    return db.execute(select(TipoCambio).where(TipoCambio.moneda == moneda,
                                               TipoCambio.fecha_vigencia <= (fecha or hoy()))
                      .order_by(TipoCambio.fecha_vigencia.desc(), TipoCambio.id.desc()).limit(1)).scalar_one_or_none()


def historial_tipo_cambio(db: Session, moneda: Moneda) -> list[TipoCambio]:
    return list(db.execute(select(TipoCambio).where(TipoCambio.moneda == moneda)
                           .order_by(TipoCambio.fecha_vigencia.desc(), TipoCambio.id.desc()).limit(100)).scalars())


def a_moneda_local(monto: Decimal, tc: TipoCambio | None) -> Decimal:
    return (monto * tc.valor).quantize(Decimal("0.01")) if tc else monto
