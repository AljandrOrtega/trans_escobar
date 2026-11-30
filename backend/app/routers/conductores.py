from fastapi import APIRouter, Depends, Query

from app.core.deps import Contexto, requiere
from app.core.permissions import P_CONDUCTORES, P_CONDUCTORES_VER
from app.models.enums import EstadoConductor
from app.routers._utils import Paginacion, paginacion
from app.schemas.common import Page
from app.schemas.conductor import ConductorCreate, ConductorOut, ConductorUpdate, ResumenConductoresOut
from app.schemas.viaje import ViajeListOut
from app.services import conductor_service, viaje_service

router = APIRouter(prefix="/conductores", tags=["Conductores"])
ver, gestionar = requiere(P_CONDUCTORES_VER), requiere(P_CONDUCTORES)


@router.get("", response_model=Page[ConductorOut], summary="UC-04 Lista con licencia y disponibilidad")
def listar(q: str | None = None, estado: EstadoConductor | None = None, solo_disponibles: bool = False,
           licencia_por_vencer_dias: int | None = Query(None, ge=0),
           disponibilidad: str | None = Query(None, description="LIBRE, POR_VENCER, ASIGNADO, LICENCIA_VENCIDA…"),
           pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    return conductor_service.listar(ctx, q=q, estado=estado, solo_disponibles=solo_disponibles,
                                    licencia_por_vencer_dias=licencia_por_vencer_dias, disponibilidad=disponibilidad,
                                    page=pag.page, page_size=pag.page_size)



@router.get("/resumen", response_model=ResumenConductoresOut, summary="Tarjetas de UC-04")
def resumen(ctx: Contexto = Depends(ver)):
    return conductor_service.resumen(ctx)


@router.post("", response_model=ConductorOut, status_code=201)
def crear(data: ConductorCreate, ctx: Contexto = Depends(gestionar)):
    c = conductor_service.crear(ctx, data)
    return conductor_service.obtener(ctx, c.id)


@router.get("/{conductor_id}", response_model=ConductorOut)
def obtener(conductor_id: int, ctx: Contexto = Depends(ver)):
    return conductor_service.obtener(ctx, conductor_id)


@router.patch("/{conductor_id}", response_model=ConductorOut, summary="Edición / renovación de licencia")
def actualizar(conductor_id: int, data: ConductorUpdate, ctx: Contexto = Depends(gestionar)):
    conductor_service.actualizar(ctx, conductor_id, data)
    return conductor_service.obtener(ctx, conductor_id)


@router.get("/{conductor_id}/viajes", response_model=Page[ViajeListOut], summary="RU-ADM-11 Historial del conductor")
def historial(conductor_id: int, pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    return viaje_service.listar(ctx, {"conductor_id": conductor_id}, pag.page, pag.page_size)
