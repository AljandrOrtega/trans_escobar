"""UC-14 Registrar y gestionar gastos de ruta y costos operativos."""
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.core.exceptions import BusinessRuleError
from app.core.timeutils import hoy
from app.models import Gasto, Liquidacion, Vehiculo, Viaje
from app.models.enums import AccionAuditoria, EstadoLiquidacion, EstadoViaje
from app.repositories.base import get_or_404, paginate
from app.schemas.finanzas import GastoCreate, GastoUpdate
from app.services import periodo_service
from app.services.auditoria_service import auditar, snapshot

MOD = "gastos"


def _viaje_editable(ctx, viaje_id: int) -> Viaje:
    v = get_or_404(ctx.db, Viaje, viaje_id, "Viaje")
    if v.estado == EstadoViaje.ANULADO:
        raise BusinessRuleError("El viaje está anulado")
    liq = ctx.db.execute(select(Liquidacion.estado).where(Liquidacion.viaje_id == v.id)).scalar_one_or_none()
    if liq == EstadoLiquidacion.CERRADA:
        raise BusinessRuleError("El viaje ya tiene la liquidación cerrada; no admite nuevos gastos", code="RN-05")
    return v


def _filtrar(stmt, *, viaje_id=None, vehiculo_id=None, categoria=None, fecha_desde=None, fecha_hasta=None):
    if viaje_id:
        stmt = stmt.where(Gasto.viaje_id == viaje_id)
    if vehiculo_id:
        stmt = stmt.where(Gasto.vehiculo_id == vehiculo_id)
    if categoria:
        stmt = stmt.where(Gasto.categoria == categoria)
    if fecha_desde:
        stmt = stmt.where(Gasto.fecha >= fecha_desde)
    if fecha_hasta:
        stmt = stmt.where(Gasto.fecha <= fecha_hasta)
    return stmt


def con_estado(db, gastos: list[Gasto]) -> list[Gasto]:
    """Estado derivado para el historial: conciliado si la liquidación del viaje está cerrada."""
    viajes = {g.viaje_id for g in gastos if g.viaje_id}
    estados = dict(db.execute(select(Liquidacion.viaje_id, Liquidacion.estado)
                              .where(Liquidacion.viaje_id.in_(viajes))).all()) if viajes else {}
    for g in gastos:
        e = estados.get(g.viaje_id)
        g.estado = ("CONCILIADO" if e == EstadoLiquidacion.CERRADA else
                    "VERIFICADO" if e == EstadoLiquidacion.BORRADOR else "REGISTRADO")
    return gastos


def resumen(ctx, **filtros) -> dict:
    from app.models.enums import CategoriaGasto as C, Moneda
    from app.services.comercial_service import tipo_cambio_vigente
    rows = dict(ctx.db.execute(_filtrar(select(Gasto.categoria, func.sum(Gasto.monto)).group_by(Gasto.categoria),
                                        **filtros)).all())
    cantidad = ctx.db.execute(_filtrar(select(func.count(Gasto.id)), **filtros)).scalar_one()
    tc = tipo_cambio_vigente(ctx.db, Moneda.USD)
    cero = Decimal("0")
    return {"total": sum(rows.values(), cero), "combustible": rows.get(C.COMBUSTIBLE, cero),
            "peajes_viaticos": sum((rows.get(k, cero) for k in (C.PEAJES, C.VIATICOS_ADICIONALES, C.ALIMENTACION)), cero),
            "cantidad": cantidad, "tipo_cambio_usd": tc.valor if tc else None}


def listar(ctx, *, viaje_id, vehiculo_id, categoria, fecha_desde, fecha_hasta, page, page_size) -> dict:
    stmt = select(Gasto).options(joinedload(Gasto.viaje), joinedload(Gasto.vehiculo)).order_by(
        Gasto.fecha.desc(), Gasto.id.desc())
    if viaje_id:
        stmt = stmt.where(Gasto.viaje_id == viaje_id)
    if vehiculo_id:
        stmt = stmt.where(Gasto.vehiculo_id == vehiculo_id)
    if categoria:
        stmt = stmt.where(Gasto.categoria == categoria)
    if fecha_desde:
        stmt = stmt.where(Gasto.fecha >= fecha_desde)
    if fecha_hasta:
        stmt = stmt.where(Gasto.fecha <= fecha_hasta)
    res = paginate(ctx.db, stmt, page, page_size)
    con_estado(ctx.db, res["items"])
    return res


def _convertir(ctx, g: Gasto, monto: Decimal, moneda, fecha) -> None:
    from app.models.enums import Moneda
    from app.services.comercial_service import tipo_cambio_vigente
    g.moneda = moneda
    if moneda == Moneda.BOB:
        g.monto, g.monto_original, g.tipo_cambio = monto, None, None
        return
    tc = tipo_cambio_vigente(ctx.db, moneda, fecha)
    if tc is None:
        raise BusinessRuleError(f"No hay tipo de cambio {moneda.value} vigente; configure la divisa",
                                code="SIN_TIPO_CAMBIO")
    g.monto_original, g.tipo_cambio = monto, tc.valor
    g.monto = (monto * tc.valor).quantize(Decimal("0.01"))


def crear(ctx, data: GastoCreate) -> Gasto:
    if data.fecha is None:
        data.fecha = hoy()
    periodo_service.validar_fecha(ctx, data.fecha)
    vehiculo_id = data.vehiculo_id
    if data.viaje_id:
        v = _viaje_editable(ctx, data.viaje_id)
        if vehiculo_id is None:
            vehiculo_id = v.tractocamion_id  # se carga automáticamente a la cuenta del camión
    if vehiculo_id:
        get_or_404(ctx.db, Vehiculo, vehiculo_id, "Vehículo")
    g = Gasto(**data.model_dump(exclude={"vehiculo_id", "monto", "moneda"}), vehiculo_id=vehiculo_id,
              registrado_por_id=ctx.usuario.id)
    _convertir(ctx, g, data.monto, data.moneda, data.fecha)
    if not data.viaje_id:
        g.pagado_con_fondos = False
    ctx.db.add(g)
    ctx.db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="gasto", entidad_id=g.id, despues=snapshot(g))
    return con_estado(ctx.db, [get_or_404(ctx.db, Gasto, g.id)])[0]


def actualizar(ctx, gasto_id: int, data: GastoUpdate) -> Gasto:
    g = get_or_404(ctx.db, Gasto, gasto_id, "Gasto")
    periodo_service.validar_periodo_abierto(ctx.db, g.fecha)
    if g.viaje_id:
        _viaje_editable(ctx, g.viaje_id)
    cambios = data.model_dump(exclude_unset=True)
    if "fecha" in cambios:
        periodo_service.validar_fecha(ctx, cambios["fecha"])
    antes = snapshot(g)
    for k, v in cambios.items():
        setattr(g, k, v)
    if "monto" in cambios and g.moneda.value != "BOB":
        _convertir(ctx, g, cambios["monto"], g.moneda, g.fecha)
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="gasto", entidad_id=g.id, antes=antes, despues=snapshot(g))
    return con_estado(ctx.db, [g])[0]


def eliminar(ctx, gasto_id: int) -> None:
    g = get_or_404(ctx.db, Gasto, gasto_id, "Gasto")
    periodo_service.validar_periodo_abierto(ctx.db, g.fecha)
    if g.viaje_id:
        _viaje_editable(ctx, g.viaje_id)
    auditar(ctx, MOD, AccionAuditoria.ELIMINAR, entidad="gasto", entidad_id=g.id, antes=snapshot(g), despues={})
    ctx.db.delete(g)
