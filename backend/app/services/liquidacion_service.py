"""UC-12 Calcular subtotal de flete, UC-13 tipo de cambio, UC-26 Hoja de liquidación y conciliación de viáticos."""
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.core.formato import bs
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.timeutils import ahora, hoy
from app.models import (
    Factura,
    Gasto,
    Liquidacion,
    PlanillaDetalle,
    PlanillaSueldos,
    Viaje,
)
from app.models.enums import (
    AccionAuditoria,
    EstadoFactura,
    EstadoLiquidacion,
    EstadoPlanilla,
    EstadoViaje,
    Moneda,
    RegularizacionSaldo,
)
from app.repositories.base import get_or_404, paginate
from app.schemas.finanzas import LiquidacionIn
from app.services import (
    comercial_service,
    parametro_service,
    periodo_service,
    viaje_service,
)
from app.services.auditoria_service import auditar, snapshot

MOD = "liquidaciones"
CENT = Decimal("0.01")
CERO = Decimal("0")


def _r(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def calcular_subtotal(ctx, v: Viaje, fecha) -> dict:
    """UC-12: toneladas netas de la boleta × tarifa vigente (convertida a Bs si está en USD)."""
    if v.boleta is None:
        raise BusinessRuleError("El viaje no tiene boleta de descarga registrada", code="SIN_BOLETA")
    tarifa = comercial_service.resolver_tarifa(ctx.db, v.cliente_id, v.producto_id, v.ruta_id, v.fecha_salida_programada)
    if tarifa is None:
        raise BusinessRuleError(f"No existe una tarifa vigente para {v.cliente.razon_social} / {v.producto.nombre}; "
                                "parametrícela en 'Tarifas por producto y ruta' antes de liquidar", code="SIN_TARIFA")
    tc = None
    if tarifa.moneda != Moneda.BOB:
        tc = comercial_service.tipo_cambio_vigente(ctx.db, tarifa.moneda, fecha)
        if tc is None:
            raise BusinessRuleError(f"La tarifa está en {tarifa.moneda.value}; configure el tipo de cambio",
                                    code="SIN_TIPO_CAMBIO")
    toneladas = v.boleta.toneladas_netas
    subtotal = _r(toneladas * tarifa.precio_tonelada * (tc.valor if tc else 1))
    return {"tarifa": tarifa, "toneladas_netas": toneladas, "precio_tonelada": tarifa.precio_tonelada,
            "moneda_tarifa": tarifa.moneda, "tipo_cambio": tc.valor if tc else None, "subtotal_flete": subtotal}


def calcular(ctx, v: Viaje, data: LiquidacionIn) -> dict:
    fecha = data.fecha_liquidacion or hoy()
    base = calcular_subtotal(ctx, v, fecha)
    merma, ret = _r(data.descuento_merma), _r(data.retenciones)
    neto = base["subtotal_flete"] - merma - ret
    if neto < 0:
        raise BusinessRuleError("La merma y retenciones superan el subtotal del flete")

    # Conciliación de viáticos (RU-CON-05)
    fondos = _r(v.total_fondos)
    gastos_viaje = ctx.db.execute(select(
        func.coalesce(func.sum(Gasto.monto), 0),
        func.coalesce(func.sum(Gasto.monto).filter(Gasto.pagado_con_fondos.is_(True)), 0),
    ).where(Gasto.viaje_id == v.id)).one()
    total_gastos, rendidos = _r(Decimal(gastos_viaje[0])), _r(Decimal(gastos_viaje[1]))
    saldo = fondos - rendidos  # >0: el chofer devuelve · <0: la empresa le reembolsa
    if saldo == 0:
        regularizacion = RegularizacionSaldo.NINGUNA
    else:
        regularizacion = data.regularizacion_saldo or RegularizacionSaldo.PLANILLA
        if regularizacion == RegularizacionSaldo.NINGUNA:
            raise BusinessRuleError("Existe un saldo de viáticos; indique si se regulariza en EFECTIVO o en PLANILLA")

    comision = _r(neto * v.conductor.comision_porcentaje / 100)
    utilidad = neto - total_gastos - comision
    margen = _r(utilidad * 100 / neto) if neto > 0 else CERO
    margen_min = parametro_service.obtener_decimal(ctx.db, "MARGEN_MINIMO_PORCENTAJE")
    return {
        "viaje_id": v.id, "viaje_codigo": v.codigo, "fecha_liquidacion": fecha,
        "toneladas_netas": base["toneladas_netas"], "tarifa_id": base["tarifa"].id,
        "precio_tonelada": base["precio_tonelada"], "moneda_tarifa": base["moneda_tarifa"],
        "tipo_cambio": base["tipo_cambio"], "subtotal_flete": base["subtotal_flete"],
        "descuento_merma": merma, "retenciones": ret, "detalle_retenciones": data.detalle_retenciones,
        "total_flete_neto": neto, "total_fondos_entregados": fondos, "total_gastos_rendidos": rendidos,
        "saldo_conductor": saldo, "regularizacion_saldo": regularizacion, "total_gastos_viaje": total_gastos,
        "comision_conductor": comision, "utilidad_viaje": utilidad, "margen_porcentaje": margen,
        "margen_bajo": margen < margen_min, "observaciones": data.observaciones,
    }


def _viaje_liquidable(ctx, viaje_id: int, viaje: Viaje | None = None) -> Viaje:
    # `viaje`: el mismo viaje ya cargado y bloqueado en esta petición (p. ej. al guardar la boleta)
    v = viaje if viaje is not None and viaje.id == viaje_id else viaje_service.obtener(ctx.db, viaje_id, for_update=True)
    if v.estado != EstadoViaje.COMPLETADO:
        raise BusinessRuleError("El viaje debe estar 'Completado / Pendiente de liquidación'")
    return v


def preview(ctx, viaje_id: int, data: LiquidacionIn) -> dict:
    v = viaje_service.obtener(ctx.db, viaje_id)
    if v.estado not in (EstadoViaje.COMPLETADO, EstadoViaje.LIQUIDADO):
        raise BusinessRuleError("El viaje debe estar 'Completado / Pendiente de liquidación'")
    return calcular(ctx, v, data)


_CAMPOS = ("fecha_liquidacion", "toneladas_netas", "tarifa_id", "precio_tonelada", "moneda_tarifa", "tipo_cambio",
           "subtotal_flete", "descuento_merma", "retenciones", "detalle_retenciones", "total_flete_neto",
           "total_fondos_entregados", "total_gastos_rendidos", "saldo_conductor", "regularizacion_saldo",
           "total_gastos_viaje", "comision_conductor", "utilidad_viaje", "margen_porcentaje", "observaciones")


def _aplicar(liq: Liquidacion, calc: dict) -> None:
    for k in _CAMPOS:
        setattr(liq, k, calc[k])


def _por_viaje(ctx, viaje_id: int) -> Liquidacion | None:
    return ctx.db.execute(select(Liquidacion).where(Liquidacion.viaje_id == viaje_id)
                          .with_for_update()).scalar_one_or_none()


def crear(ctx, viaje_id: int, data: LiquidacionIn, viaje: Viaje | None = None) -> Liquidacion:
    v = _viaje_liquidable(ctx, viaje_id, viaje)
    if _por_viaje(ctx, viaje_id):
        raise ConflictError("El viaje ya tiene una hoja de liquidación; edítela mientras esté en borrador")
    calc = calcular(ctx, v, data)
    periodo_service.validar_fecha(ctx, calc["fecha_liquidacion"])
    liq = Liquidacion(viaje_id=v.id, estado=EstadoLiquidacion.BORRADOR, generado_por_id=ctx.usuario.id)
    _aplicar(liq, calc)
    ctx.db.add(liq)
    ctx.db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="liquidacion", entidad_id=liq.id, despues=snapshot(liq),
            descripcion=f"Liquidación de {v.codigo}: neto {bs(liq.total_flete_neto)}")
    return liq


def actualizar(ctx, liquidacion_id: int, data: LiquidacionIn) -> Liquidacion:
    liq = get_or_404(ctx.db, Liquidacion, liquidacion_id, "Liquidación", for_update=True)
    if liq.estado == EstadoLiquidacion.CERRADA:
        raise BusinessRuleError("La liquidación está cerrada y es inalterable", code="LIQUIDACION_CERRADA")
    v = _viaje_liquidable(ctx, liq.viaje_id)
    calc = calcular(ctx, v, data)
    periodo_service.validar_fecha(ctx, calc["fecha_liquidacion"])
    antes = snapshot(liq)
    _aplicar(liq, calc)
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="liquidacion", entidad_id=liq.id, antes=antes,
            despues=snapshot(liq))
    return liq


def cerrar(ctx, liquidacion_id: int) -> Liquidacion:
    """UC-26 paso 7: aprueba y cierra; queda inmutable (RU-CON-07)."""
    liq = get_or_404(ctx.db, Liquidacion, liquidacion_id, "Liquidación", for_update=True)
    if liq.estado == EstadoLiquidacion.CERRADA:
        raise BusinessRuleError("La liquidación ya está cerrada")
    v = _viaje_liquidable(ctx, liq.viaje_id)
    # Recalcula con los mismos parámetros por si cambiaron gastos o fondos desde el borrador
    calc = calcular(ctx, v, LiquidacionIn(
        fecha_liquidacion=liq.fecha_liquidacion, descuento_merma=liq.descuento_merma, retenciones=liq.retenciones,
        detalle_retenciones=liq.detalle_retenciones, regularizacion_saldo=liq.regularizacion_saldo
        if liq.regularizacion_saldo != RegularizacionSaldo.NINGUNA else None, observaciones=liq.observaciones))
    periodo_service.validar_periodo_abierto(ctx.db, calc["fecha_liquidacion"])
    _aplicar(liq, calc)
    liq.estado = EstadoLiquidacion.CERRADA
    liq.cerrado_por_id = ctx.usuario.id
    liq.cerrado_en = ahora()
    v.estado = EstadoViaje.LIQUIDADO
    auditar(ctx, MOD, AccionAuditoria.CERRAR, entidad="liquidacion", entidad_id=liq.id, despues=snapshot(liq),
            descripcion=f"Cierre de liquidación {v.codigo}")
    return liq


def reabrir(ctx, liquidacion_id: int, motivo: str) -> Liquidacion:
    """RU-CON-07: solo con autorización expresa de Gerencia."""
    liq = get_or_404(ctx.db, Liquidacion, liquidacion_id, "Liquidación", for_update=True)
    if liq.estado != EstadoLiquidacion.CERRADA:
        raise BusinessRuleError("La liquidación no está cerrada")
    periodo_service.validar_periodo_abierto(ctx.db, liq.fecha_liquidacion)
    if ctx.db.execute(select(Factura.id).where(Factura.viaje_id == liq.viaje_id,
                                               Factura.estado != EstadoFactura.ANULADA)).first():
        raise BusinessRuleError("El viaje ya fue facturado; anule la factura antes de reabrir la liquidación")
    v = get_or_404(ctx.db, Viaje, liq.viaje_id)
    en_planilla = ctx.db.execute(select(PlanillaSueldos.id).join(PlanillaDetalle).where(
        PlanillaDetalle.conductor_id == v.conductor_id, PlanillaSueldos.estado != EstadoPlanilla.BORRADOR,
        PlanillaSueldos.anio == liq.fecha_liquidacion.year, PlanillaSueldos.mes == liq.fecha_liquidacion.month)).first()
    if en_planilla:
        raise BusinessRuleError("La liquidación ya está incluida en una planilla de sueldos aprobada")
    liq.estado = EstadoLiquidacion.BORRADOR
    liq.cerrado_en = None
    v.estado = EstadoViaje.COMPLETADO
    auditar(ctx, MOD, AccionAuditoria.REABRIR, entidad="liquidacion", entidad_id=liq.id,
            descripcion=f"Reapertura de liquidación {v.codigo}: {motivo}")
    return liq


def obtener(ctx, liquidacion_id: int) -> Liquidacion:
    return get_or_404(ctx.db, Liquidacion, liquidacion_id, "Liquidación")


def por_viaje(ctx, viaje_id: int) -> Liquidacion:
    liq = ctx.db.execute(select(Liquidacion).where(Liquidacion.viaje_id == viaje_id)).scalar_one_or_none()
    if liq is None:
        raise NotFoundError("El viaje no tiene hoja de liquidación")
    return liq


def listar(ctx, *, estado, cliente_id, fecha_desde, fecha_hasta, margen_bajo, page, page_size) -> dict:
    stmt = select(Liquidacion).options(joinedload(Liquidacion.viaje)).order_by(
        Liquidacion.fecha_liquidacion.desc(), Liquidacion.id.desc())
    if estado:
        stmt = stmt.where(Liquidacion.estado == estado)
    if cliente_id:
        stmt = stmt.where(Liquidacion.viaje.has(Viaje.cliente_id == cliente_id))
    if fecha_desde:
        stmt = stmt.where(Liquidacion.fecha_liquidacion >= fecha_desde)
    if fecha_hasta:
        stmt = stmt.where(Liquidacion.fecha_liquidacion <= fecha_hasta)
    if margen_bajo:
        stmt = stmt.where(Liquidacion.margen_porcentaje <
                          parametro_service.obtener_decimal(ctx.db, "MARGEN_MINIMO_PORCENTAJE"))
    return paginate(ctx.db, stmt, page, page_size)


def a_dict(ctx, liq: Liquidacion) -> dict:
    margen_min = parametro_service.obtener_decimal(ctx.db, "MARGEN_MINIMO_PORCENTAJE")
    d = {k: getattr(liq, k) for k in _CAMPOS}
    d.update(id=liq.id, viaje_id=liq.viaje_id, viaje_codigo=liq.viaje.codigo, estado=liq.estado,
             cerrado_en=liq.cerrado_en, margen_bajo=liq.margen_porcentaje < margen_min)
    return d
