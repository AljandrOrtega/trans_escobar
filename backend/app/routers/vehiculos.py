from fastapi import APIRouter, Depends

from app.core.deps import Contexto, requiere
from app.core.permissions import P_FLOTA, P_FLOTA_VER
from app.models.enums import EstadoVehiculo, TipoVehiculo
from app.routers._utils import Paginacion, paginacion
from app.schemas.common import Page
from app.schemas.flota import (
    CambioEstadoVehiculoIn,
    ComponenteIn,
    ComponenteUpdate,
    ResumenFlotaOut,
    VehiculoCreate,
    VehiculoDetalleOut,
    VehiculoOut,
    VehiculoUpdate,
)
from app.schemas.viaje import LecturaOdometroOut
from app.services import flota_service

router = APIRouter(prefix="/vehiculos", tags=["Flota"])
ver, gestionar = requiere(P_FLOTA_VER), requiere(P_FLOTA)


@router.get("", response_model=Page[VehiculoOut], summary="UC-03 Lista de flota con estado operativo")
def listar(q: str | None = None, tipo: TipoVehiculo | None = None, estado: EstadoVehiculo | None = None,
           activo: bool | None = True, solo_disponibles: bool = False,
           pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    return flota_service.listar(ctx, q=q, tipo=tipo, estado=estado, activo=activo, solo_disponibles=solo_disponibles,
                                page=pag.page, page_size=pag.page_size)


@router.get("/resumen", response_model=ResumenFlotaOut, summary="Totales por estado (tarjetas del catálogo)")
def resumen(ctx: Contexto = Depends(ver)):
    return flota_service.resumen(ctx)


@router.post("", response_model=VehiculoDetalleOut, status_code=201)
def crear(data: VehiculoCreate, ctx: Contexto = Depends(gestionar)):
    v = flota_service.crear(ctx, data)
    return flota_service.detalle(ctx.db, flota_service.obtener(ctx.db, v.id))


@router.get("/{vehiculo_id}", response_model=VehiculoDetalleOut, summary="Ficha técnica + componentes")
def obtener(vehiculo_id: int, ctx: Contexto = Depends(ver)):
    return flota_service.detalle(ctx.db, flota_service.obtener(ctx.db, vehiculo_id))


@router.patch("/{vehiculo_id}", response_model=VehiculoDetalleOut)
def actualizar(vehiculo_id: int, data: VehiculoUpdate, ctx: Contexto = Depends(gestionar)):
    v = flota_service.actualizar(ctx, vehiculo_id, data)
    return flota_service.detalle(ctx.db, v)


@router.post("/{vehiculo_id}/estado", response_model=VehiculoDetalleOut, summary="UC-03 alt. A cambio de estado")
def cambiar_estado(vehiculo_id: int, data: CambioEstadoVehiculoIn, ctx: Contexto = Depends(gestionar)):
    v = flota_service.cambiar_estado(ctx, vehiculo_id, data.estado, data.motivo)
    return flota_service.detalle(ctx.db, v)


@router.post("/{vehiculo_id}/componentes", response_model=VehiculoDetalleOut, status_code=201)
def agregar_componente(vehiculo_id: int, data: ComponenteIn, ctx: Contexto = Depends(gestionar)):
    flota_service.agregar_componente(ctx, vehiculo_id, data)
    ctx.db.expire_all()
    return flota_service.detalle(ctx.db, flota_service.obtener(ctx.db, vehiculo_id))


@router.patch("/{vehiculo_id}/componentes/{componente_id}", response_model=VehiculoDetalleOut)
def actualizar_componente(vehiculo_id: int, componente_id: int, data: ComponenteUpdate,
                          ctx: Contexto = Depends(gestionar)):
    flota_service.actualizar_componente(ctx, vehiculo_id, componente_id, data)
    return flota_service.detalle(ctx.db, flota_service.obtener(ctx.db, vehiculo_id))


@router.get("/{vehiculo_id}/lecturas", response_model=Page[LecturaOdometroOut], summary="Historial de odómetro")
def lecturas(vehiculo_id: int, pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    return flota_service.historial_lecturas(ctx, vehiculo_id, pag.page, pag.page_size)
