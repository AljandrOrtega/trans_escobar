from datetime import date

from fastapi import APIRouter, Depends

from app.core.deps import Contexto, requiere
from app.core.permissions import P_LIQ, P_LIQ_REABRIR, P_LIQ_VER
from app.models.enums import EstadoLiquidacion
from app.routers._utils import Paginacion, archivo, paginacion
from app.schemas.common import Page
from app.schemas.finanzas import (
    LiquidacionCreate,
    LiquidacionIn,
    LiquidacionOut,
    ReabrirIn,
)
from app.services import (
    export_service,
    liquidacion_service,
    parametro_service,
    viaje_service,
)

router = APIRouter(prefix="/liquidaciones", tags=["Liquidaciones"])
ver, gestionar = requiere(P_LIQ_VER), requiere(P_LIQ)


@router.post("/preview", response_model=LiquidacionOut, summary="UC-12/UC-26 Calcular sin guardar")
def preview(data: LiquidacionCreate, ctx: Contexto = Depends(gestionar)):
    return liquidacion_service.preview(ctx, data.viaje_id, data)


@router.get("", response_model=Page[LiquidacionOut])
def listar(estado: EstadoLiquidacion | None = None, cliente_id: int | None = None, fecha_desde: date | None = None,
           fecha_hasta: date | None = None, margen_bajo: bool = False,
           pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    res = liquidacion_service.listar(ctx, estado=estado, cliente_id=cliente_id, fecha_desde=fecha_desde,
                                     fecha_hasta=fecha_hasta, margen_bajo=margen_bajo, page=pag.page,
                                     page_size=pag.page_size)
    res["items"] = [liquidacion_service.a_dict(ctx, l) for l in res["items"]]
    return res


@router.post("", response_model=LiquidacionOut, status_code=201, summary="UC-26 Generar hoja de liquidación (borrador)")
def crear(data: LiquidacionCreate, ctx: Contexto = Depends(gestionar)):
    return liquidacion_service.a_dict(ctx, liquidacion_service.crear(ctx, data.viaje_id, data))


@router.get("/por-viaje/{viaje_id}", response_model=LiquidacionOut)
def por_viaje(viaje_id: int, ctx: Contexto = Depends(ver)):
    return liquidacion_service.a_dict(ctx, liquidacion_service.por_viaje(ctx, viaje_id))


@router.get("/{liquidacion_id}", response_model=LiquidacionOut)
def obtener(liquidacion_id: int, ctx: Contexto = Depends(ver)):
    return liquidacion_service.a_dict(ctx, liquidacion_service.obtener(ctx, liquidacion_id))


@router.put("/{liquidacion_id}", response_model=LiquidacionOut, summary="Editar mientras está en borrador")
def actualizar(liquidacion_id: int, data: LiquidacionIn, ctx: Contexto = Depends(gestionar)):
    return liquidacion_service.a_dict(ctx, liquidacion_service.actualizar(ctx, liquidacion_id, data))


@router.post("/{liquidacion_id}/cerrar", response_model=LiquidacionOut, summary="Aprobar y cerrar (inmutable)")
def cerrar(liquidacion_id: int, ctx: Contexto = Depends(gestionar)):
    return liquidacion_service.a_dict(ctx, liquidacion_service.cerrar(ctx, liquidacion_id))


@router.post("/{liquidacion_id}/reabrir", response_model=LiquidacionOut, summary="RU-CON-07 Solo Gerencia")
def reabrir(liquidacion_id: int, data: ReabrirIn, ctx: Contexto = Depends(requiere(P_LIQ_REABRIR))):
    return liquidacion_service.a_dict(ctx, liquidacion_service.reabrir(ctx, liquidacion_id, data.motivo))


@router.get("/{liquidacion_id}/pdf", summary="UC-16 Comprobante de liquidación en PDF")
def pdf(liquidacion_id: int, ctx: Contexto = Depends(ver)):
    liq = liquidacion_service.obtener(ctx, liquidacion_id)
    if liq.estado != EstadoLiquidacion.CERRADA:
        from app.core.exceptions import BusinessRuleError
        raise BusinessRuleError("El comprobante requiere estar completo y aprobado (cerrado) para exportarse")
    v = viaje_service.obtener(ctx.db, liq.viaje_id)
    contenido = export_service.pdf_liquidacion(parametro_service.obtener(ctx.db, "NOMBRE_EMPRESA"),
                                               parametro_service.obtener(ctx.db, "NIT_EMPRESA"),
                                               liquidacion_service.a_dict(ctx, liq), v)
    return archivo(contenido, f"liquidacion_{v.codigo}.pdf", export_service.PDF)
