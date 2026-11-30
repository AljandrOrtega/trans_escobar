from datetime import date

from fastapi import APIRouter, Depends

from app.core.deps import Contexto, requiere
from app.core.permissions import P_FACTURAS, P_FACTURAS_VER
from app.models.enums import EstadoFactura
from app.routers._utils import Paginacion, paginacion
from app.schemas.common import Page
from app.schemas.finanzas import (
    AnularFacturaIn,
    FacturaCreate,
    FacturaDetalleOut,
    FacturaOut,
    PagoIn,
)
from app.schemas.viaje import ViajeListOut
from app.services import facturacion_service

router = APIRouter(prefix="/facturas", tags=["Facturación y cuentas por cobrar"])
ver, gestionar = requiere(P_FACTURAS_VER), requiere(P_FACTURAS)


@router.get("/pendientes", response_model=Page[ViajeListOut], summary="Viajes liquidados pendientes de facturar")
def pendientes(cliente_id: int | None = None, pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    return facturacion_service.pendientes_de_facturar(ctx, cliente_id, pag.page, pag.page_size)


@router.get("", response_model=Page[FacturaOut])
def listar(cliente_id: int | None = None, estado: EstadoFactura | None = None, con_saldo: bool = False,
           fecha_desde: date | None = None, fecha_hasta: date | None = None, q: str | None = None,
           pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    return facturacion_service.listar(ctx, cliente_id=cliente_id, estado=estado, con_saldo=con_saldo,
                                      fecha_desde=fecha_desde, fecha_hasta=fecha_hasta, q=q,
                                      page=pag.page, page_size=pag.page_size)


@router.post("", response_model=FacturaDetalleOut, status_code=201, summary="UC-27 Registrar factura")
def crear(data: FacturaCreate, ctx: Contexto = Depends(gestionar)):
    return facturacion_service.crear(ctx, data)


@router.get("/{factura_id}", response_model=FacturaDetalleOut)
def obtener(factura_id: int, ctx: Contexto = Depends(ver)):
    return facturacion_service.obtener(ctx, factura_id)


@router.post("/{factura_id}/pagos", response_model=FacturaDetalleOut, status_code=201,
             summary="UC-27 alt. A Registrar pago o abono")
def pagar(factura_id: int, data: PagoIn, ctx: Contexto = Depends(gestionar)):
    return facturacion_service.registrar_pago(ctx, factura_id, data)


@router.post("/{factura_id}/anular", response_model=FacturaOut)
def anular(factura_id: int, data: AnularFacturaIn, ctx: Contexto = Depends(gestionar)):
    return facturacion_service.anular(ctx, factura_id, data.motivo)
