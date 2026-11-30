"""Reportes y tableros: UC-22 rentabilidad, RU-GER-02 dashboard, RU-GER-04 CxC, RU-CON-06 libro de ventas,
RU-GER-08 combustible, RU-CON-13 estructura de costos, RU-GER-15 km por camión."""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import and_, extract, func, or_, select
from sqlalchemy.orm import joinedload

from app.core.timeutils import hoy
from app.models import (
    Conductor,
    Factura,
    Gasto,
    Liquidacion,
    PlanillaDetalle,
    PlanillaSueldos,
    Vehiculo,
    Viaje,
)
from app.models.enums import (
    TIPOS_MOTORIZADOS,
    VIAJE_ACTIVO,
    CategoriaGasto,
    EstadoConductor,
    EstadoFactura,
    EstadoLiquidacion,
    EstadoPlanilla,
    EstadoVehiculo,
    EstadoViaje,
)
from app.services import mantenimiento_service, parametro_service

CERO = Decimal("0")


def rango_por_defecto(desde: date | None, hasta: date | None) -> tuple[date, date]:
    h = hoy()
    return desde or h.replace(day=1), hasta or h


def _d(x) -> Decimal:
    return Decimal(x or 0)


def _margen(utilidad: Decimal, ingreso: Decimal) -> Decimal:
    return (utilidad * 100 / ingreso).quantize(Decimal("0.01")) if ingreso else CERO


def _meses(desde: date, hasta: date) -> list[tuple[int, int]]:
    out, y, m = [], desde.year, desde.month
    while (y, m) <= (hasta.year, hasta.month):
        out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _liquidaciones(ctx, desde: date, hasta: date, cliente_id=None, vehiculo_id=None):
    stmt = (select(Liquidacion).join(Viaje, Viaje.id == Liquidacion.viaje_id)
            .options(joinedload(Liquidacion.viaje).joinedload(Viaje.cliente),
                     joinedload(Liquidacion.viaje).joinedload(Viaje.tractocamion),
                     joinedload(Liquidacion.viaje).joinedload(Viaje.conductor))
            .where(Liquidacion.estado == EstadoLiquidacion.CERRADA,
                   Liquidacion.fecha_liquidacion.between(desde, hasta))
            .order_by(Liquidacion.fecha_liquidacion))
    if cliente_id:
        stmt = stmt.where(Viaje.cliente_id == cliente_id)
    if vehiculo_id:
        stmt = stmt.where(Viaje.tractocamion_id == vehiculo_id)
    return ctx.db.execute(stmt).unique().scalars().all()


# ---------------- Rentabilidad (UC-22) ----------------
def rentabilidad_por_viaje(ctx, desde, hasta, cliente_id=None, vehiculo_id=None) -> list[dict]:
    desde, hasta = rango_por_defecto(desde, hasta)
    out = []
    for liq in _liquidaciones(ctx, desde, hasta, cliente_id, vehiculo_id):
        v = liq.viaje
        out.append({"viaje_id": v.id, "codigo": v.codigo, "fecha_liquidacion": liq.fecha_liquidacion,
                    "cliente": v.cliente.razon_social, "placa": v.tractocamion.placa,
                    "conductor": v.conductor.nombre_completo, "toneladas": liq.toneladas_netas,
                    "distancia_km": v.distancia_km, "ingreso": liq.total_flete_neto,
                    "gastos": liq.total_gastos_viaje, "comision": liq.comision_conductor,
                    "utilidad": liq.utilidad_viaje, "margen_porcentaje": liq.margen_porcentaje})
    return out


def rentabilidad_por_cliente(ctx, desde, hasta) -> list[dict]:
    """RU-GER-06: identifica los clientes más rentables del periodo."""
    filas = rentabilidad_por_viaje(ctx, desde, hasta)
    agg: dict[str, dict] = {}
    for f in filas:
        a = agg.setdefault(f["cliente"], {"cliente": f["cliente"], "viajes": 0, "toneladas": CERO, "ingreso": CERO,
                                          "gastos": CERO, "comision": CERO, "utilidad": CERO})
        a["viajes"] += 1
        for k in ("toneladas", "ingreso", "gastos", "comision", "utilidad"):
            a[k] += f[k]
    out = list(agg.values())
    for a in out:
        a["margen_porcentaje"] = _margen(a["utilidad"], a["ingreso"])
    return sorted(out, key=lambda a: a["utilidad"], reverse=True)


def rentabilidad_por_unidad(ctx, desde, hasta, cliente_id=None, vehiculo_id=None) -> list[dict]:
    """RU-GER-05: ganancia neta real camión por camión (incluye mantenimiento y gastos propios del camión)."""
    desde, hasta = rango_por_defecto(desde, hasta)
    agg: dict[int, dict] = {}

    def fila(vid, placa):
        return agg.setdefault(vid, {"vehiculo_id": vid, "placa": placa, "viajes": 0, "km_recorridos": 0,
                                    "ingreso": CERO, "gastos_viajes": CERO, "comisiones": CERO,
                                    "gastos_unidad": CERO, "mantenimiento": CERO})

    for liq in _liquidaciones(ctx, desde, hasta, cliente_id, vehiculo_id):
        v = liq.viaje
        a = fila(v.tractocamion_id, v.tractocamion.placa)
        a["viajes"] += 1
        a["km_recorridos"] += v.distancia_km or 0
        a["ingreso"] += liq.total_flete_neto
        a["gastos_viajes"] += liq.total_gastos_viaje
        a["comisiones"] += liq.comision_conductor
    if cliente_id is None:  # los costos propios del camión no se atribuyen a un cliente
        stmt = (select(Vehiculo.id, Vehiculo.placa, func.sum(Gasto.monto)).join(Gasto, Gasto.vehiculo_id == Vehiculo.id)
                .where(Gasto.viaje_id.is_(None), Gasto.fecha.between(desde, hasta)))
        if vehiculo_id:
            stmt = stmt.where(Vehiculo.id == vehiculo_id)
        for vid, placa, total in ctx.db.execute(stmt.group_by(Vehiculo.id, Vehiculo.placa)):
            fila(vid, placa)["gastos_unidad"] += _d(total)
        for m in mantenimiento_service.costo_por_unidad(ctx, vehiculo_id, desde, hasta):
            fila(m["vehiculo_id"], m["placa"])["mantenimiento"] += m["costo_total"]
    out = []
    for a in agg.values():
        a["utilidad"] = a["ingreso"] - a["gastos_viajes"] - a["comisiones"] - a["gastos_unidad"] - a["mantenimiento"]
        a["margen_porcentaje"] = _margen(a["utilidad"], a["ingreso"])
        out.append(a)
    return sorted(out, key=lambda a: a["utilidad"], reverse=True)


def _costo_personal(ctx, desde: date, hasta: date) -> Decimal:
    """Costo de choferes del rango, mes por mes:
    - Mes con planilla (en cualquier estado): sueldo base + comisiones + bonificaciones − descuentos de la planilla.
    - Mes sin planilla: estimación = sueldos base de los choferes vigentes ese mes + comisiones de las liquidaciones
      cerradas. (Antes solo se sumaban las comisiones y el costo de personal quedaba muy por debajo del real.)
    Tres consultas en total, sin importar cuántos meses abarque el rango."""
    meses = _meses(desde, hasta)
    anios = {a for a, _ in meses}
    planillas = {(a, m): _d(t) for a, m, t in ctx.db.execute(
        select(PlanillaSueldos.anio, PlanillaSueldos.mes,
               func.sum(PlanillaDetalle.sueldo_base + PlanillaDetalle.comisiones + PlanillaDetalle.bonificaciones
                        - PlanillaDetalle.descuentos))
        .join(PlanillaDetalle, PlanillaDetalle.planilla_id == PlanillaSueldos.id)
        .where(PlanillaSueldos.anio.in_(anios))
        .group_by(PlanillaSueldos.anio, PlanillaSueldos.mes))}
    anio_liq, mes_liq = extract("year", Liquidacion.fecha_liquidacion), extract("month", Liquidacion.fecha_liquidacion)
    comisiones = {(int(a), int(m)): _d(t) for a, m, t in ctx.db.execute(
        select(anio_liq, mes_liq, func.sum(Liquidacion.comision_conductor))
        .where(Liquidacion.estado == EstadoLiquidacion.CERRADA, Liquidacion.fecha_liquidacion.between(desde, hasta))
        .group_by(anio_liq, mes_liq))}
    choferes = ctx.db.execute(select(Conductor.sueldo_base, Conductor.created_at)
                              .where(Conductor.estado != EstadoConductor.INACTIVO)).all()

    total = CERO
    for anio, mes in meses:
        if (anio, mes) in planillas:
            total += planillas[(anio, mes)]
            continue
        fin_mes = date(anio + (mes == 12), mes % 12 + 1, 1)  # primer día del mes siguiente
        sueldos = sum((_d(s) for s, creado in choferes if creado is None or creado.date() < fin_mes), CERO)
        total += sueldos + comisiones.get((anio, mes), CERO)
    return total


def consolidado(ctx, desde, hasta, cliente_id: int | None = None, vehiculo_id: int | None = None) -> dict:
    """UC-22 paso 4-5: ingresos − gastos de ruta − sueldos − mantenimiento."""
    desde, hasta = rango_por_defecto(desde, hasta)
    if cliente_id or vehiculo_id:
        return _consolidado_filtrado(ctx, desde, hasta, cliente_id, vehiculo_id)
    db = ctx.db
    ingresos = _d(db.execute(select(func.sum(Liquidacion.total_flete_neto)).where(
        Liquidacion.estado == EstadoLiquidacion.CERRADA, Liquidacion.fecha_liquidacion.between(desde, hasta))).scalar_one())
    viajes = db.execute(select(func.count(Liquidacion.id)).where(
        Liquidacion.estado == EstadoLiquidacion.CERRADA, Liquidacion.fecha_liquidacion.between(desde, hasta))).scalar_one()
    gastos = _d(db.execute(select(func.sum(Gasto.monto)).where(Gasto.fecha.between(desde, hasta))).scalar_one())
    mant = sum((m["costo_total"] for m in mantenimiento_service.costo_por_unidad(ctx, None, desde, hasta)), CERO)
    personal = _costo_personal(ctx, desde, hasta)
    egresos = gastos + mant + personal
    utilidad = ingresos - egresos
    return {"desde": desde, "hasta": hasta, "viajes_liquidados": viajes, "ingresos": ingresos,
            "gastos_ruta": gastos, "mantenimiento": mant, "costo_personal": personal, "egresos": egresos,
            "utilidad_neta": utilidad, "margen_porcentaje": _margen(utilidad, ingresos)}


def _consolidado_filtrado(ctx, desde, hasta, cliente_id, vehiculo_id) -> dict:
    """Consolidado de un cliente y/o un tractocamión: el costo de personal se toma de las comisiones de sus
    viajes; el mantenimiento y los gastos propios del camión solo se imputan al filtrar por unidad."""
    liqs = _liquidaciones(ctx, desde, hasta, cliente_id, vehiculo_id)
    ingresos = sum((liq.total_flete_neto for liq in liqs), CERO)
    personal = sum((liq.comision_conductor for liq in liqs), CERO)
    viajes_ids = select(Viaje.id).where(Viaje.estado != EstadoViaje.ANULADO)
    if cliente_id:
        viajes_ids = viajes_ids.where(Viaje.cliente_id == cliente_id)
    if vehiculo_id:
        viajes_ids = viajes_ids.where(Viaje.tractocamion_id == vehiculo_id)
    cond = Gasto.viaje_id.in_(viajes_ids)
    if vehiculo_id and not cliente_id:
        cond = or_(cond, and_(Gasto.viaje_id.is_(None), Gasto.vehiculo_id == vehiculo_id))
    gastos = _d(ctx.db.execute(select(func.sum(Gasto.monto)).where(cond, Gasto.fecha.between(desde, hasta))).scalar_one())
    mant = CERO
    if vehiculo_id and not cliente_id:
        mant = sum((m["costo_total"] for m in mantenimiento_service.costo_por_unidad(ctx, vehiculo_id, desde, hasta)), CERO)
    egresos = gastos + mant + personal
    utilidad = ingresos - egresos
    return {"desde": desde, "hasta": hasta, "viajes_liquidados": len(liqs), "ingresos": ingresos,
            "gastos_ruta": gastos, "mantenimiento": mant, "costo_personal": personal, "egresos": egresos,
            "utilidad_neta": utilidad, "margen_porcentaje": _margen(utilidad, ingresos)}


# ---------------- Dashboards ----------------
def dashboard_financiero(ctx, desde=None, hasta=None) -> dict:
    """RU-GER-02 / RU-GER-16: KPIs del periodo + serie de 6 meses + meta de facturación."""
    desde, hasta = rango_por_defecto(desde, hasta)
    kpis = consolidado(ctx, desde, hasta)
    serie = []
    ref = hasta.replace(day=1)
    for i in range(5, -1, -1):
        y, m = ref.year, ref.month - i
        while m <= 0:
            y, m = y - 1, m + 12
        ini = date(y, m, 1)
        fin = (date(y + (m == 12), (m % 12) + 1, 1) - timedelta(days=1))
        c = consolidado(ctx, ini, min(fin, hoy()))
        serie.append({"mes": f"{y}-{m:02d}", "ingresos": c["ingresos"], "egresos": c["egresos"],
                      "utilidad": c["utilidad_neta"]})
    facturado = _d(ctx.db.execute(select(func.sum(Factura.monto)).where(
        Factura.estado != EstadoFactura.ANULADA, Factura.fecha_emision.between(desde, hasta))).scalar_one())
    meta = parametro_service.obtener_decimal(ctx.db, "META_FACTURACION_MENSUAL")
    cxc = _d(ctx.db.execute(select(func.sum(Factura.saldo_pendiente)).where(
        Factura.estado.in_([EstadoFactura.PENDIENTE, EstadoFactura.PARCIAL]))).scalar_one())
    margen_min = parametro_service.obtener_decimal(ctx.db, "MARGEN_MINIMO_PORCENTAJE")
    bajos = ctx.db.execute(select(func.count(Liquidacion.id)).where(
        Liquidacion.estado == EstadoLiquidacion.CERRADA, Liquidacion.fecha_liquidacion.between(desde, hasta),
        Liquidacion.margen_porcentaje < margen_min)).scalar_one()
    return {"kpis": kpis, "serie_mensual": serie, "facturado": facturado, "meta_facturacion": meta,
            "cumplimiento_meta_porcentaje": _margen(facturado, meta) if meta else None,
            "cuentas_por_cobrar": cxc, "viajes_margen_bajo": bajos,
            "top_clientes": rentabilidad_por_cliente(ctx, desde, hasta)[:5]}


def dashboard_operativo(ctx) -> dict:
    db = ctx.db
    flota = {e.value: 0 for e in EstadoVehiculo}
    for estado, n in db.execute(select(Vehiculo.estado, func.count()).where(Vehiculo.activo.is_(True))
                                .group_by(Vehiculo.estado)):
        flota[estado.value] = n
    viajes = {e.value: 0 for e in VIAJE_ACTIVO}
    for estado, n in db.execute(select(Viaje.estado, func.count()).where(Viaje.estado.in_(VIAJE_ACTIVO))
                                .group_by(Viaje.estado)):
        viajes[estado.value] = n
    pendientes = db.execute(select(func.count()).where(Viaje.estado == EstadoViaje.COMPLETADO)).scalar_one()
    al = alertas_generales(ctx)
    return {"flota_por_estado": flota, "viajes_activos_por_estado": viajes, "viajes_pendientes_liquidar": pendientes,
            "alertas": {k: len(v) for k, v in al.items()}}


# ---------------- Contables ----------------
def cuentas_por_cobrar(ctx, cliente_id: int | None = None) -> list[dict]:
    """RU-GER-04: saldos por cliente y antigüedad de deuda."""
    stmt = select(Factura).where(Factura.estado.in_([EstadoFactura.PENDIENTE, EstadoFactura.PARCIAL]))
    if cliente_id:
        stmt = stmt.where(Factura.cliente_id == cliente_id)
    h = hoy()
    agg: dict[int, dict] = {}
    for f in ctx.db.execute(stmt).scalars():
        a = agg.setdefault(f.cliente_id, {"cliente_id": f.cliente_id, "razon_social": f.razon_social, "nit": f.nit,
                                          "facturas": 0, "total": CERO, "d0_30": CERO, "d31_60": CERO,
                                          "d61_90": CERO, "d90_mas": CERO})
        dias = (h - f.fecha_emision).days
        clave = "d0_30" if dias <= 30 else "d31_60" if dias <= 60 else "d61_90" if dias <= 90 else "d90_mas"
        a[clave] += f.saldo_pendiente
        a["total"] += f.saldo_pendiente
        a["facturas"] += 1
    return sorted(agg.values(), key=lambda a: a["total"], reverse=True)


def libro_ventas(ctx, desde, hasta) -> list[dict]:
    """RU-CON-06: facturas emitidas en el rango con su estado de pago."""
    desde, hasta = rango_por_defecto(desde, hasta)
    rows = ctx.db.execute(select(Factura).options(joinedload(Factura.viaje))
                          .where(Factura.fecha_emision.between(desde, hasta))
                          .order_by(Factura.fecha_emision, Factura.numero_factura)).unique().scalars()
    return [{"fecha_emision": f.fecha_emision, "numero_factura": f.numero_factura, "nit": f.nit,
             "razon_social": f.razon_social, "viaje": f.viaje.codigo, "concepto": f.concepto,
             "monto": f.monto if f.estado != EstadoFactura.ANULADA else CERO,
             "pagado": (f.monto - f.saldo_pendiente) if f.estado != EstadoFactura.ANULADA else CERO,
             "saldo": f.saldo_pendiente, "estado": f.estado.value} for f in rows]


def combustible_por_unidad(ctx, desde, hasta) -> list[dict]:
    """RU-GER-08: gasto en diésel frente al kilometraje recorrido."""
    desde, hasta = rango_por_defecto(desde, hasta)
    comb = {r[0]: r for r in ctx.db.execute(
        select(Gasto.vehiculo_id, func.sum(Gasto.monto), func.sum(Gasto.litros))
        .where(Gasto.categoria == CategoriaGasto.COMBUSTIBLE, Gasto.fecha.between(desde, hasta))
        .group_by(Gasto.vehiculo_id))}
    km = {r[0]: _d(r[1]) for r in ctx.db.execute(
        select(Viaje.tractocamion_id, func.sum(Viaje.odometro_final - Viaje.odometro_inicial))
        .where(Viaje.odometro_final.is_not(None), func.date(Viaje.fecha_cierre).between(desde, hasta))
        .group_by(Viaje.tractocamion_id))}
    vehiculos = ctx.db.execute(select(Vehiculo).where(Vehiculo.tipo.in_(TIPOS_MOTORIZADOS),
                                                      Vehiculo.activo.is_(True)).order_by(Vehiculo.placa)).scalars()
    out = []
    for v in vehiculos:
        _, monto, litros = comb.get(v.id, (v.id, 0, 0))
        monto, litros, kms = _d(monto), _d(litros), km.get(v.id, CERO)
        out.append({"vehiculo_id": v.id, "placa": v.placa, "gasto_combustible": monto, "litros": litros,
                    "km_recorridos": kms,
                    "costo_por_km": (monto / kms).quantize(Decimal("0.01")) if kms else None,
                    "km_por_litro": (kms / litros).quantize(Decimal("0.01")) if litros else None})
    return out


def estructura_costos(ctx, desde, hasta) -> list[dict]:
    """RU-CON-13: egresos por categoría (para gráfico de pastel)."""
    desde, hasta = rango_por_defecto(desde, hasta)
    out = [{"categoria": c.value, "monto": _d(t)} for c, t in ctx.db.execute(
        select(Gasto.categoria, func.sum(Gasto.monto)).where(Gasto.fecha.between(desde, hasta))
        .group_by(Gasto.categoria))]
    mant = sum((m["costo_total"] for m in mantenimiento_service.costo_por_unidad(ctx, None, desde, hasta)), CERO)
    out.append({"categoria": "MANTENIMIENTO", "monto": mant})
    out.append({"categoria": "PERSONAL", "monto": _costo_personal(ctx, desde, hasta)})
    total = sum((x["monto"] for x in out), CERO)
    for x in out:
        x["porcentaje"] = _margen(x["monto"], total)
    return sorted([x for x in out if x["monto"]], key=lambda x: x["monto"], reverse=True)


def km_por_camion_mensual(ctx, desde, hasta) -> list[dict]:
    """RU-GER-15: km recorridos por tractocamión por mes (para gráfico de barras)."""
    desde, hasta = rango_por_defecto(desde, hasta)
    mes = func.to_char(Viaje.fecha_cierre, "YYYY-MM")
    rows = ctx.db.execute(
        select(Vehiculo.placa, mes, func.sum(Viaje.odometro_final - Viaje.odometro_inicial), func.count(Viaje.id))
        .join(Vehiculo, Vehiculo.id == Viaje.tractocamion_id)
        .where(Viaje.odometro_final.is_not(None), func.date(Viaje.fecha_cierre).between(desde, hasta))
        .group_by(Vehiculo.placa, mes).order_by(mes, Vehiculo.placa))
    return [{"placa": r[0], "mes": r[1], "km": int(r[2] or 0), "viajes": r[3]} for r in rows]


# ---------------- Alertas ----------------
def alertas_generales(ctx) -> dict[str, list[dict]]:
    """Centro de notificaciones (RNF-03): licencias, documentos, mantenimiento y margen bajo."""
    db, h = ctx.db, hoy()
    dias_lic = parametro_service.obtener_int(db, "DIAS_ALERTA_LICENCIA")
    dias_doc = parametro_service.obtener_int(db, "DIAS_ALERTA_DOCUMENTOS_VEHICULO")
    licencias = [{"conductor_id": c.id, "conductor": c.nombre_completo, "vencimiento": c.licencia_vencimiento,
                  "dias": (c.licencia_vencimiento - h).days,
                  "nivel": "VENCIDO" if c.licencia_vencimiento < h else "PROXIMO"}
                 for c in db.execute(select(Conductor).where(
                     Conductor.estado != EstadoConductor.INACTIVO,
                     Conductor.licencia_vencimiento <= h + timedelta(days=dias_lic))
                     .order_by(Conductor.licencia_vencimiento)).scalars()]
    documentos = []
    for v in db.execute(select(Vehiculo).where(Vehiculo.activo.is_(True))).scalars():
        for nombre, fecha in (("SOAT", v.soat_vencimiento), ("Inspección técnica", v.inspeccion_tecnica_vencimiento)):
            if fecha and fecha <= h + timedelta(days=dias_doc):
                documentos.append({"vehiculo_id": v.id, "placa": v.placa, "documento": nombre, "vencimiento": fecha,
                                   "dias": (fecha - h).days, "nivel": "VENCIDO" if fecha < h else "PROXIMO"})
    margen_min = parametro_service.obtener_decimal(db, "MARGEN_MINIMO_PORCENTAJE")
    margen = [{"liquidacion_id": l.id, "viaje_id": l.viaje_id, "codigo": l.viaje.codigo,
               "margen_porcentaje": l.margen_porcentaje, "margen_minimo": margen_min}
              for l in db.execute(select(Liquidacion).options(joinedload(Liquidacion.viaje)).where(
                  Liquidacion.fecha_liquidacion >= h - timedelta(days=30),
                  Liquidacion.margen_porcentaje < margen_min)).scalars()]
    return {"mantenimiento": mantenimiento_service.alertas(ctx), "licencias": licencias,
            "documentos_vehiculo": sorted(documentos, key=lambda d: d["dias"]), "margen_bajo": margen}
