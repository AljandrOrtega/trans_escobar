from datetime import date

from fastapi import APIRouter, Depends

from app.core.deps import Contexto, requiere
from app.core.exceptions import NotFoundError
from app.core.permissions import P_DIVISAS, P_LIQ, P_TARIFAS, P_TARIFAS_VER
from app.core.timeutils import hoy
from app.models.enums import Moneda
from app.routers._utils import Paginacion, paginacion
from app.schemas.comercial import (
    TarifaAjusteIn,
    TarifaCreate,
    TarifaOut,
    TipoCambioIn,
    TipoCambioOut,
)
from app.schemas.common import Page
from app.services import comercial_service

router = APIRouter(tags=["Tarifas y divisas"])
ver, gestionar = requiere(P_TARIFAS_VER), requiere(P_TARIFAS)


@router.get("/tarifas", response_model=Page[TarifaOut], summary="UC-25 Tarifas por producto y ruta")
def listar(cliente_id: int | None = None, producto_id: int | None = None, ruta_id: int | None = None,
           solo_vigentes: bool = False, pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    return comercial_service.listar_tarifas(ctx, cliente_id=cliente_id, producto_id=producto_id, ruta_id=ruta_id,
                                            solo_vigentes=solo_vigentes, page=pag.page, page_size=pag.page_size)


@router.get("/tarifas/resolver", response_model=TarifaOut, summary="Tarifa que se aplicaría (UC-12)")
def resolver(cliente_id: int, producto_id: int, ruta_id: int, fecha: date | None = None,
             ctx: Contexto = Depends(ver)):
    t = comercial_service.resolver_tarifa(ctx.db, cliente_id, producto_id, ruta_id, fecha or hoy())
    if t is None:
        raise NotFoundError("No existe tarifa vigente para esa combinación")
    return t


@router.post("/tarifas", response_model=TarifaOut, status_code=201)
def crear(data: TarifaCreate, ctx: Contexto = Depends(gestionar)):
    return comercial_service.crear_tarifa(ctx, data)


@router.post("/tarifas/{tarifa_id}/ajustar", response_model=TarifaOut, summary="UC-25 alt. A Ajustar tarifa")
def ajustar(tarifa_id: int, data: TarifaAjusteIn, ctx: Contexto = Depends(gestionar)):
    return comercial_service.ajustar_tarifa(ctx, tarifa_id, data)


@router.delete("/tarifas/{tarifa_id}", response_model=TarifaOut, summary="Desactivar tarifa")
def desactivar(tarifa_id: int, ctx: Contexto = Depends(gestionar)):
    return comercial_service.desactivar_tarifa(ctx, tarifa_id)


@router.get("/tipos-cambio", response_model=list[TipoCambioOut], summary="UC-13 Historial de tipo de cambio")
def tipos_cambio(moneda: Moneda = Moneda.USD, ctx: Contexto = Depends(requiere(P_DIVISAS, P_LIQ))):
    return comercial_service.historial_tipo_cambio(ctx.db, moneda)


@router.get("/tipos-cambio/vigente", response_model=TipoCambioOut | None)
def tipo_cambio_vigente(moneda: Moneda = Moneda.USD, ctx: Contexto = Depends(requiere(P_DIVISAS, P_LIQ))):
    return comercial_service.tipo_cambio_vigente(ctx.db, moneda)


@router.post("/tipos-cambio", response_model=TipoCambioOut, status_code=201)
def registrar_tipo_cambio(data: TipoCambioIn, ctx: Contexto = Depends(requiere(P_DIVISAS))):
    return comercial_service.registrar_tipo_cambio(ctx, data)
