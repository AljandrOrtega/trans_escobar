from datetime import date

from fastapi import APIRouter, Depends

from app.core.deps import Contexto, requiere
from app.core.permissions import P_MANT, P_MANT_VER
from app.models.enums import EstadoOrdenTrabajo, TipoComponente, TipoMantenimiento
from app.routers._utils import Formato, Paginacion, exportar, paginacion
from app.schemas.common import Page
from app.schemas.mantenimiento import (
    ResumenAlertasOut,
    AlertaMantenimientoOut,
    CierreOrdenIn,
    OrdenTrabajoCreate,
    OrdenTrabajoOut,
)
from app.schemas.reportes import CostoMantenimientoUnidad, CostoProveedor
from app.services import mantenimiento_service

router = APIRouter(prefix="/mantenimiento", tags=["Mantenimiento"])
ver, gestionar = requiere(P_MANT_VER), requiere(P_MANT)


@router.get("/alertas", response_model=list[AlertaMantenimientoOut], summary="UC-19 Alertas preventivas por km")
def alertas(tipo_componente: TipoComponente | None = None, q: str | None = None, ctx: Contexto = Depends(ver)):
    return mantenimiento_service.alertas(ctx, tipo_componente.value if tipo_componente else None, q)


@router.get("/alertas/resumen", response_model=ResumenAlertasOut, summary="Tarjetas de UC-19")
def alertas_resumen(ctx: Contexto = Depends(ver)):
    return mantenimiento_service.resumen_alertas(ctx)


@router.get("/ordenes", response_model=Page[OrdenTrabajoOut])
def listar(vehiculo_id: int | None = None, tipo: TipoMantenimiento | None = None,
           estado: EstadoOrdenTrabajo | None = None, proveedor: str | None = None,
           fecha_desde: date | None = None, fecha_hasta: date | None = None,
           pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    return mantenimiento_service.listar(ctx, vehiculo_id=vehiculo_id, tipo=tipo, estado=estado, proveedor=proveedor,
                                        fecha_desde=fecha_desde, fecha_hasta=fecha_hasta, page=pag.page,
                                        page_size=pag.page_size)


@router.post("/ordenes", response_model=OrdenTrabajoOut, status_code=201,
             summary="UC-20 Registrar OT (con 'cierre' se registra el servicio ya ejecutado)")
def crear(data: OrdenTrabajoCreate, ctx: Contexto = Depends(gestionar)):
    return mantenimiento_service.crear(ctx, data)


@router.get("/ordenes/{orden_id}", response_model=OrdenTrabajoOut)
def obtener(orden_id: int, ctx: Contexto = Depends(ver)):
    return mantenimiento_service.obtener(ctx, orden_id)


@router.post("/ordenes/{orden_id}/cerrar", response_model=OrdenTrabajoOut, summary="UC-20/UC-24 Cerrar OT")
def cerrar(orden_id: int, data: CierreOrdenIn, ctx: Contexto = Depends(gestionar)):
    return mantenimiento_service.cerrar(ctx, orden_id, data)


@router.get("/costos", response_model=list[CostoMantenimientoUnidad], summary="UC-21 Costo por unidad")
def costos(vehiculo_id: int | None = None, desde: date | None = None, hasta: date | None = None,
           formato: Formato = Formato.json, ctx: Contexto = Depends(ver)):
    filas = mantenimiento_service.costo_por_unidad(ctx, vehiculo_id, desde, hasta)
    cols = [("placa", "Placa"), ("tipo_vehiculo", "Tipo"), ("cantidad_ordenes", "OT"),
            ("costo_repuestos", "Repuestos"), ("costo_mano_obra", "Mano de obra"),
            ("costo_preventivo", "Preventivo"), ("costo_correctivo", "Correctivo"), ("costo_total", "Total Bs")]
    return exportar(ctx, formato, "Costo de mantenimiento por unidad", cols, filas, "costo_mantenimiento", desde, hasta)


@router.get("/costos/proveedores", response_model=list[CostoProveedor], summary="RU-CON-10 Egresos por taller")
def costos_proveedor(desde: date | None = None, hasta: date | None = None, formato: Formato = Formato.json,
                     ctx: Contexto = Depends(ver)):
    filas = mantenimiento_service.costo_por_proveedor(ctx, desde, hasta)
    cols = [("taller_proveedor", "Taller / proveedor"), ("cantidad_ordenes", "OT"), ("costo_total", "Total Bs")]
    return exportar(ctx, formato, "Egresos por taller / proveedor", cols, filas, "egresos_talleres", desde, hasta)
