from datetime import date

from fastapi import APIRouter, Depends

from app.core.deps import Contexto, requiere
from app.core.permissions import P_REP_CONTABLES, P_REP_OPERATIVOS, P_REP_RENTABILIDAD
from app.routers._utils import Formato, exportar
from app.schemas import reportes as R
from app.services import reporte_service as rs

router = APIRouter(prefix="/reportes", tags=["Reportes y dashboard"])
gerencia = requiere(P_REP_RENTABILIDAD)
contable = requiere(P_REP_CONTABLES)
operativo = requiere(P_REP_OPERATIVOS, P_REP_RENTABILIDAD)


@router.get("/dashboard/financiero", response_model=R.DashboardFinanciero, summary="RU-GER-02 Panel ejecutivo")
def dashboard_financiero(desde: date | None = None, hasta: date | None = None, ctx: Contexto = Depends(gerencia)):
    return rs.dashboard_financiero(ctx, desde, hasta)


@router.get("/dashboard/operativo", response_model=R.DashboardOperativo, summary="Estado de flota, viajes y alertas")
def dashboard_operativo(ctx: Contexto = Depends(operativo)):
    return rs.dashboard_operativo(ctx)


@router.get("/alertas", response_model=R.Alertas, response_model_exclude_none=True,
            summary="Centro de notificaciones (mantenimiento, licencias, documentos, margen)")
def alertas(ctx: Contexto = Depends(operativo)):
    data = rs.alertas_generales(ctx)
    if not ctx.puede(P_REP_RENTABILIDAD):
        data.pop("margen_bajo", None)  # RNF-05: información de utilidades solo para Gerencia
    return data


# ---------- Rentabilidad (solo Gerente) ----------
@router.get("/rentabilidad/consolidado", response_model=R.Consolidado, summary="UC-22 Utilidad neta del periodo")
def consolidado(desde: date | None = None, hasta: date | None = None, cliente_id: int | None = None,
                vehiculo_id: int | None = None, ctx: Contexto = Depends(gerencia)):
    return rs.consolidado(ctx, desde, hasta, cliente_id, vehiculo_id)


@router.get("/rentabilidad/ejecutivo.pdf", summary="UC-22 Exportar reporte ejecutivo en PDF")
def ejecutivo_pdf(desde: date | None = None, hasta: date | None = None, cliente_id: int | None = None,
                  vehiculo_id: int | None = None, ctx: Contexto = Depends(gerencia)):
    from app.models import Cliente, Vehiculo
    from app.routers._utils import archivo
    from app.services import export_service, parametro_service
    d, h = rs.rango_por_defecto(desde, hasta)
    kpis = rs.consolidado(ctx, d, h, cliente_id, vehiculo_id)
    unidades = rs.rentabilidad_por_unidad(ctx, d, h, cliente_id, vehiculo_id)
    clientes = [] if cliente_id else rs.rentabilidad_por_cliente(ctx, d, h)
    cli = ctx.db.get(Cliente, cliente_id) if cliente_id else None
    veh = ctx.db.get(Vehiculo, vehiculo_id) if vehiculo_id else None
    filtros = f"Cliente: {cli.razon_social if cli else 'Todos los clientes'} · Unidad: {veh.placa if veh else 'Toda la flota'}"
    pdf = export_service.pdf_ejecutivo(parametro_service.obtener(ctx.db, "NOMBRE_EMPRESA"),
                                       parametro_service.obtener(ctx.db, "NIT_EMPRESA"),
                                       f"Periodo: {d:%d/%m/%Y} al {h:%d/%m/%Y}", filtros, kpis, unidades, clientes)
    return archivo(pdf, f"dashboard_rentabilidad_{d:%Y%m%d}_{h:%Y%m%d}.pdf", export_service.PDF)


@router.get("/rentabilidad/viajes", response_model=list[R.RentabilidadViaje])
def rent_viajes(desde: date | None = None, hasta: date | None = None, cliente_id: int | None = None,
                vehiculo_id: int | None = None, formato: Formato = Formato.json, ctx: Contexto = Depends(gerencia)):
    d, h = rs.rango_por_defecto(desde, hasta)
    filas = rs.rentabilidad_por_viaje(ctx, d, h, cliente_id, vehiculo_id)
    cols = [("codigo", "Viaje"), ("fecha_liquidacion", "Fecha"), ("cliente", "Cliente"), ("placa", "Placa"),
            ("conductor", "Conductor"), ("toneladas", "Ton"), ("ingreso", "Ingreso"), ("gastos", "Gastos"),
            ("comision", "Comisión"), ("utilidad", "Utilidad"), ("margen_porcentaje", "Margen %")]
    return exportar(ctx, formato, "Rentabilidad por viaje", cols, filas, "rentabilidad_viajes", d, h)


@router.get("/rentabilidad/clientes", response_model=list[R.RentabilidadCliente], summary="RU-GER-06")
def rent_clientes(desde: date | None = None, hasta: date | None = None, formato: Formato = Formato.json,
                  ctx: Contexto = Depends(gerencia)):
    d, h = rs.rango_por_defecto(desde, hasta)
    cols = [("cliente", "Cliente"), ("viajes", "Viajes"), ("toneladas", "Ton"), ("ingreso", "Ingreso"),
            ("gastos", "Gastos"), ("comision", "Comisiones"), ("utilidad", "Utilidad"), ("margen_porcentaje", "Margen %")]
    return exportar(ctx, formato, "Rentabilidad por cliente", cols, rs.rentabilidad_por_cliente(ctx, d, h),
                    "rentabilidad_clientes", d, h)


@router.get("/rentabilidad/unidades", response_model=list[R.RentabilidadUnidad], summary="RU-GER-05")
def rent_unidades(desde: date | None = None, hasta: date | None = None, cliente_id: int | None = None,
                  vehiculo_id: int | None = None, formato: Formato = Formato.json, ctx: Contexto = Depends(gerencia)):
    d, h = rs.rango_por_defecto(desde, hasta)
    cols = [("placa", "Placa"), ("viajes", "Viajes"), ("km_recorridos", "Km"), ("ingreso", "Ingreso"),
            ("gastos_viajes", "Gastos viajes"), ("comisiones", "Comisiones"), ("gastos_unidad", "Gastos unidad"),
            ("mantenimiento", "Mantenimiento"), ("utilidad", "Utilidad"), ("margen_porcentaje", "Margen %")]
    return exportar(ctx, formato, "Rentabilidad por unidad", cols,
                    rs.rentabilidad_por_unidad(ctx, d, h, cliente_id, vehiculo_id),
                    "rentabilidad_unidades", d, h)


@router.get("/combustible", response_model=list[R.CombustibleUnidad], summary="RU-GER-08 Diésel vs km")
def combustible(desde: date | None = None, hasta: date | None = None, formato: Formato = Formato.json,
                ctx: Contexto = Depends(gerencia)):
    d, h = rs.rango_por_defecto(desde, hasta)
    cols = [("placa", "Placa"), ("gasto_combustible", "Gasto Bs"), ("litros", "Litros"), ("km_recorridos", "Km"),
            ("costo_por_km", "Bs/km"), ("km_por_litro", "km/l")]
    return exportar(ctx, formato, "Consumo de combustible por unidad", cols, rs.combustible_por_unidad(ctx, d, h),
                    "combustible", d, h)


@router.get("/km-mensual", response_model=list[R.KmMensual], summary="RU-GER-15 Km por camión por mes")
def km_mensual(desde: date | None = None, hasta: date | None = None, ctx: Contexto = Depends(operativo)):
    return rs.km_por_camion_mensual(ctx, desde, hasta)


# ---------- Contables ----------
@router.get("/cuentas-por-cobrar", response_model=list[R.CuentaPorCobrar], summary="RU-GER-04 Saldos y antigüedad")
def cxc(cliente_id: int | None = None, formato: Formato = Formato.json,
        ctx: Contexto = Depends(requiere(P_REP_CONTABLES, P_REP_RENTABILIDAD))):
    cols = [("razon_social", "Cliente"), ("nit", "NIT"), ("facturas", "Facturas"), ("d0_30", "0-30 días"),
            ("d31_60", "31-60"), ("d61_90", "61-90"), ("d90_mas", "+90"), ("total", "Total Bs")]
    return exportar(ctx, formato, "Cuentas por cobrar", cols, rs.cuentas_por_cobrar(ctx, cliente_id), "cxc")


@router.get("/libro-ventas", response_model=list[R.LibroVentasFila], summary="RU-CON-06 Libro de ventas")
def libro_ventas(desde: date | None = None, hasta: date | None = None, formato: Formato = Formato.json,
                 ctx: Contexto = Depends(contable)):
    d, h = rs.rango_por_defecto(desde, hasta)
    cols = [("fecha_emision", "Fecha"), ("numero_factura", "Factura"), ("nit", "NIT"), ("razon_social", "Cliente"),
            ("viaje", "Viaje"), ("concepto", "Concepto"), ("monto", "Monto"), ("pagado", "Pagado"),
            ("saldo", "Saldo"), ("estado", "Estado")]
    return exportar(ctx, formato, "Libro de ventas", cols, rs.libro_ventas(ctx, d, h), "libro_ventas", d, h)


@router.get("/estructura-costos", response_model=list[R.CostoCategoria], summary="RU-CON-13 Egresos por categoría")
def estructura_costos(desde: date | None = None, hasta: date | None = None,
                      ctx: Contexto = Depends(requiere(P_REP_CONTABLES, P_REP_RENTABILIDAD))):
    return rs.estructura_costos(ctx, desde, hasta)
