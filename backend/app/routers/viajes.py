from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from app.core.deps import Contexto, requiere
from app.core.permissions import (
    P_BOLETAS,
    P_ODOMETRO,
    P_PORTAL_CHOFER,
    P_VIAJES,
    P_VIAJES_VER,
)
from app.models import LecturaOdometro
from app.models.enums import EstadoViaje
from app.routers._utils import Formato, Paginacion, exportar, paginacion
from app.schemas.common import Page
from app.schemas.viaje import (
    ViajesPageOut,
    AnularViajeIn,
    BoletaIn,
    FondoIn,
    FondoOut,
    IncidenciaIn,
    IncidenciaOut,
    LecturaOdometroIn,
    LecturaOdometroOut,
    LecturaResultadoOut,
    ViajeCreate,
    ViajeDetalleOut,
    ViajeListOut,
    ViajeUpdate,
)
from app.services import viaje_service

router = APIRouter(prefix="/viajes", tags=["Viajes"])
ver, programar = requiere(P_VIAJES_VER), requiere(P_VIAJES)
en_ruta = requiere(P_ODOMETRO, P_PORTAL_CHOFER)

COLUMNAS = [("codigo", "Código"), ("cliente_razon_social", "Cliente"), ("tractocamion_placa", "Placa"),
            ("semirremolque_placa", "Semirremolque"), ("conductor_nombre", "Chofer"), ("ruta_nombre", "Ruta"),
            ("producto_nombre", "Producto"), ("estado", "Estado"), ("toneladas_netas", "Toneladas"),
            ("distancia_km", "Km"), ("fecha_salida_programada", "Salida"), ("fecha_cierre", "Cierre")]


@router.get("", response_model=ViajesPageOut, summary="UC-10/UC-11 Planilla general con búsqueda avanzada")
def listar(
    q: str | None = Query(None, description="Código de viaje"),
    buscar: str | None = Query(None, description="Código, placa de camión o chofer"),
    estado: list[EstadoViaje] | None = Query(None),
    cliente_id: int | None = None, conductor_id: int | None = None, vehiculo_id: int | None = None,
    producto_id: int | None = None, ruta_id: int | None = None,
    placa: str | None = None, conductor: str | None = None, cliente: str | None = None, producto: str | None = None,
    origen: str | None = None, destino: str | None = None,
    fecha_desde: date | None = None, fecha_hasta: date | None = None, sin_factura: bool = False,
    pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver),
):
    filtros = dict(q=q, buscar=buscar, estados=estado, cliente_id=cliente_id, conductor_id=conductor_id, vehiculo_id=vehiculo_id,
                   producto_id=producto_id, ruta_id=ruta_id, placa=placa, conductor=conductor, cliente=cliente,
                   producto=producto, origen=origen, destino=destino, fecha_desde=fecha_desde,
                   fecha_hasta=fecha_hasta, sin_factura=sin_factura)
    return viaje_service.listar(ctx, filtros, pag.page, pag.page_size)


@router.get("/exportar", summary="Planilla general en Excel o PDF")
def exportar_planilla(formato: Formato = Formato.xlsx, estado: list[EstadoViaje] | None = Query(None),
                      buscar: str | None = None,
                      fecha_desde: date | None = None, fecha_hasta: date | None = None,
                      cliente_id: int | None = None, conductor_id: int | None = None, vehiculo_id: int | None = None,
                      producto_id: int | None = None, origen: str | None = None, destino: str | None = None,
                      ctx: Contexto = Depends(ver)):
    # Mismos criterios de búsqueda avanzada que la planilla en pantalla (UC-11)
    res = viaje_service.listar(ctx, dict(buscar=buscar, estados=estado, fecha_desde=fecha_desde, fecha_hasta=fecha_hasta,
                                         cliente_id=cliente_id, conductor_id=conductor_id, vehiculo_id=vehiculo_id,
                                         producto_id=producto_id, origen=origen, destino=destino),
                               1, 200_000)
    filas = [ViajeListOut.model_validate(v).model_dump() for v in res["items"]]
    return exportar(ctx, formato, "Planilla general de viajes", COLUMNAS, filas, "planilla_viajes",
                    fecha_desde, fecha_hasta)


@router.get("/en-curso", response_model=dict[str, list[ViajeListOut]], summary="RU-ADM-08 Viajes activos por estado")
def en_curso(ctx: Contexto = Depends(ver)):
    return viaje_service.en_curso(ctx)


@router.post("", response_model=ViajeDetalleOut, status_code=201, summary="UC-06 Programar viaje y asignar viáticos")
def crear(data: ViajeCreate, ctx: Contexto = Depends(programar)):
    return viaje_service.detalle(ctx.db, viaje_service.crear(ctx, data))


@router.get("/{viaje_id}", response_model=ViajeDetalleOut)
def obtener(viaje_id: int, ctx: Contexto = Depends(ver)):
    return viaje_service.detalle(ctx.db, viaje_service.obtener(ctx.db, viaje_id))


@router.patch("/{viaje_id}", response_model=ViajeDetalleOut, summary="UC-06 alt. A Reasignar unidad o chofer")
def actualizar(viaje_id: int, data: ViajeUpdate, ctx: Contexto = Depends(programar)):
    return viaje_service.detalle(ctx.db, viaje_service.actualizar(ctx, viaje_id, data))


@router.post("/{viaje_id}/anular", response_model=ViajeDetalleOut)
def anular(viaje_id: int, data: AnularViajeIn, ctx: Contexto = Depends(programar)):
    viaje_service.anular(ctx, viaje_id, data.motivo)
    return viaje_service.detalle(ctx.db, viaje_service.obtener(ctx.db, viaje_id))


@router.post("/{viaje_id}/fondos", response_model=FondoOut, status_code=201, summary="Entrega adicional de fondos")
def agregar_fondo(viaje_id: int, data: FondoIn, ctx: Contexto = Depends(programar)):
    return viaje_service.agregar_fondo(ctx, viaje_id, data)


@router.post("/{viaje_id}/lecturas", response_model=LecturaResultadoOut,
             summary="UC-17 Registrar lectura de odómetro (chofer o administrador)")
def registrar_lectura(viaje_id: int, data: LecturaOdometroIn, ctx: Contexto = Depends(en_ruta)):
    res = viaje_service.registrar_lectura(ctx, viaje_id, data.tipo, data.lectura)
    return {"viaje": ViajeDetalleOut.model_validate(viaje_service.detalle(ctx.db, res["viaje"])),
            "alerta_mantenimiento": res["alerta_mantenimiento"],
            "detail": "Lectura registrada con éxito" + (
                ". ¡Atención! La unidad alcanzó el kilometraje de mantenimiento preventivo"
                if res["alerta_mantenimiento"] else "")}


@router.get("/{viaje_id}/lecturas", response_model=list[LecturaOdometroOut])
def lecturas(viaje_id: int, ctx: Contexto = Depends(requiere(P_VIAJES_VER, P_PORTAL_CHOFER))):
    v = viaje_service.obtener(ctx.db, viaje_id)
    if not ctx.puede(P_VIAJES_VER):
        viaje_service.verificar_acceso_chofer(ctx, v)
    return ctx.db.execute(select(LecturaOdometro).where(LecturaOdometro.viaje_id == viaje_id)
                          .order_by(LecturaOdometro.fecha_hora)).scalars().all()


@router.post("/{viaje_id}/entrega", response_model=ViajeDetalleOut, summary="RU-CHO-03 Marcar 'Carga entregada'")
def marcar_entrega(viaje_id: int, ctx: Contexto = Depends(en_ruta)):
    return viaje_service.detalle(ctx.db, viaje_service.marcar_entrega(ctx, viaje_id))


@router.post("/{viaje_id}/incidencias", response_model=IncidenciaOut, status_code=201,
             summary="RU-ADM-10 Registrar incidencia en ruta")
def incidencia(viaje_id: int, data: IncidenciaIn, ctx: Contexto = Depends(requiere(P_VIAJES, P_PORTAL_CHOFER))):
    return viaje_service.registrar_incidencia(ctx, viaje_id, data)


@router.post("/{viaje_id}/boleta", response_model=ViajeDetalleOut, status_code=201,
             summary="UC-07 Registrar boleta final de descarga")
def boleta(viaje_id: int, data: BoletaIn, ctx: Contexto = Depends(requiere(P_BOLETAS))):
    return viaje_service.detalle(ctx.db, viaje_service.registrar_boleta(ctx, viaje_id, data))
