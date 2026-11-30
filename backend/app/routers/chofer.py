"""Portal del chofer (UC-17, UC-18, RU-CHO-04). Pensado para el celular."""
from fastapi import APIRouter, Depends

from app.core.deps import Contexto, requiere
from app.core.permissions import P_PORTAL_CHOFER
from app.models.enums import EstadoViaje
from app.routers._utils import Paginacion, paginacion
from app.schemas.common import Page
from app.schemas.conductor import ConductorOut, PerfilChoferOut
from app.schemas.viaje import ViajeDetalleOut, ViajeListOut
from app.services import conductor_service, parametro_service, viaje_service

router = APIRouter(prefix="/mi", tags=["Portal del chofer"])
chofer = requiere(P_PORTAL_CHOFER)


@router.get("/perfil", response_model=PerfilChoferOut, summary="Datos del conductor y alerta de licencia")
def perfil(ctx: Contexto = Depends(chofer)):
    c = viaje_service.conductor_de_usuario(ctx)
    data = ConductorOut.model_validate(conductor_service.enriquecer(ctx.db, [c])[0])
    dias_alerta = parametro_service.obtener_int(ctx.db, "DIAS_ALERTA_LICENCIA")
    alerta = None
    if data.dias_para_vencer_licencia < 0:
        alerta = "Su licencia de conducir está vencida. No podrá recibir nuevos viajes."
    elif data.dias_para_vencer_licencia <= dias_alerta:
        alerta = f"Su licencia vence en {data.dias_para_vencer_licencia} días. Tramite su renovación."
    return {"conductor": data, "alerta_licencia": alerta}


@router.get("/viaje-activo", response_model=ViajeDetalleOut | None,
            summary="UC-18 Viáticos asignados y estado de la ruta (null si no tiene)")
def viaje_activo(ctx: Contexto = Depends(chofer)):
    c = viaje_service.conductor_de_usuario(ctx)
    v = viaje_service.viaje_activo_de(ctx, c)
    return viaje_service.detalle(ctx.db, v) if v else None


@router.get("/viajes", response_model=Page[ViajeListOut], summary="UC-18 alt. A Historial de viajes realizados")
def historial(pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(chofer)):
    c = viaje_service.conductor_de_usuario(ctx)
    return viaje_service.listar(ctx, {"conductor_id": c.id, "estados": [
        EstadoViaje.COMPLETADO, EstadoViaje.LIQUIDADO]}, pag.page, pag.page_size)


@router.get("/viajes/{viaje_id}", response_model=ViajeDetalleOut)
def detalle(viaje_id: int, ctx: Contexto = Depends(chofer)):
    v = viaje_service.obtener(ctx.db, viaje_id)
    viaje_service.verificar_acceso_chofer(ctx, v)
    return viaje_service.detalle(ctx.db, v)
