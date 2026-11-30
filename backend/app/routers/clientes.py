from fastapi import APIRouter, Depends, Query

from app.core.deps import Contexto, requiere
from app.core.permissions import P_CLIENTES, P_CLIENTES_VER
from app.models import Cliente
from app.repositories.base import get_or_404
from app.routers._utils import Paginacion, paginacion
from app.schemas.comercial import (ClienteAltaComercialIn, ClienteCreate, ClienteListadoOut, ClienteOut, ClienteUpdate,
                                   ResumenClientesOut)
from app.schemas.common import Page
from app.services import comercial_service

router = APIRouter(prefix="/clientes", tags=["Clientes"])
ver, gestionar = requiere(P_CLIENTES_VER), requiere(P_CLIENTES)


@router.get("", response_model=Page[ClienteListadoOut], summary="UC-05 Catálogo de clientes (con tarifa vigente)")
def listar(q: str | None = None, activo: bool | None = None,
           producto_id: int | None = Query(None, description="Filtro 'Grano': clientes con tarifa vigente de ese producto"),
           pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    return comercial_service.listar_clientes(ctx, q=q, activo=activo, producto_id=producto_id, con_tarifa=True,
                                             page=pag.page, page_size=pag.page_size)


@router.get("/resumen", response_model=ResumenClientesOut, summary="Tarjetas de UC-05")
def resumen(ctx: Contexto = Depends(ver)):
    return comercial_service.resumen_clientes(ctx)


@router.post("/alta-comercial", response_model=ClienteListadoOut, status_code=201,
             summary="Nuevo cliente + tarifa por grano y ruta (una transacción)")
def alta_comercial(data: ClienteAltaComercialIn, ctx: Contexto = Depends(gestionar)):
    return comercial_service.alta_comercial(ctx, data)


@router.post("", response_model=ClienteOut, status_code=201)
def crear(data: ClienteCreate, ctx: Contexto = Depends(gestionar)):
    return comercial_service.crear_cliente(ctx, data)


@router.get("/{cliente_id}", response_model=ClienteOut)
def obtener(cliente_id: int, ctx: Contexto = Depends(ver)):
    return get_or_404(ctx.db, Cliente, cliente_id, "Cliente")


@router.patch("/{cliente_id}", response_model=ClienteOut)
def actualizar(cliente_id: int, data: ClienteUpdate, ctx: Contexto = Depends(gestionar)):
    return comercial_service.actualizar_cliente(ctx, cliente_id, data)
