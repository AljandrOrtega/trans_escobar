from datetime import date

from fastapi import APIRouter, Depends, Response

from app.core.deps import Contexto, requiere
from app.core.permissions import P_GASTOS, P_GASTOS_VER
from app.models.enums import CategoriaGasto
from app.routers._utils import Formato, Paginacion, exportar, paginacion
from app.schemas.common import Page
from app.schemas.finanzas import GastoCreate, GastoOut, GastoUpdate, ResumenGastosOut
from app.services import gasto_service

router = APIRouter(prefix="/gastos", tags=["Gastos de ruta"])
ver, gestionar = requiere(P_GASTOS_VER), requiere(P_GASTOS)


@router.get("", response_model=Page[GastoOut], summary="UC-14 Lista de gastos con filtros")
def listar(viaje_id: int | None = None, vehiculo_id: int | None = None, categoria: CategoriaGasto | None = None,
           fecha_desde: date | None = None, fecha_hasta: date | None = None,
           pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(ver)):
    return gasto_service.listar(ctx, viaje_id=viaje_id, vehiculo_id=vehiculo_id, categoria=categoria,
                                fecha_desde=fecha_desde, fecha_hasta=fecha_hasta, page=pag.page,
                                page_size=pag.page_size)


@router.get("/resumen", response_model=ResumenGastosOut, summary="Tarjetas de UC-13/UC-14")
def resumen(vehiculo_id: int | None = None, fecha_desde: date | None = None, fecha_hasta: date | None = None,
            ctx: Contexto = Depends(ver)):
    return gasto_service.resumen(ctx, vehiculo_id=vehiculo_id, fecha_desde=fecha_desde, fecha_hasta=fecha_hasta)


@router.get("/exportar")
def exportar_gastos(formato: Formato = Formato.xlsx, fecha_desde: date | None = None, fecha_hasta: date | None = None,
                    vehiculo_id: int | None = None, ctx: Contexto = Depends(ver)):
    res = gasto_service.listar(ctx, viaje_id=None, vehiculo_id=vehiculo_id, categoria=None, fecha_desde=fecha_desde,
                               fecha_hasta=fecha_hasta, page=1, page_size=200_000)
    filas = [GastoOut.model_validate(g).model_dump() for g in res["items"]]
    cols = [("fecha", "Fecha"), ("categoria", "Categoría"), ("viaje_codigo", "Viaje"), ("vehiculo_placa", "Placa"),
            ("monto_original", "Monto original"), ("moneda", "Moneda"), ("tipo_cambio", "T.C."),
            ("monto", "Monto Bs"), ("litros", "Litros"), ("numero_comprobante", "Comprobante"),
            ("descripcion", "Descripción")]
    return exportar(ctx, formato, "Gastos de ruta y costos operativos", cols, filas, "gastos", fecha_desde, fecha_hasta)


@router.post("", response_model=GastoOut, status_code=201)
def crear(data: GastoCreate, ctx: Contexto = Depends(gestionar)):
    return gasto_service.crear(ctx, data)


@router.patch("/{gasto_id}", response_model=GastoOut)
def actualizar(gasto_id: int, data: GastoUpdate, ctx: Contexto = Depends(gestionar)):
    return gasto_service.actualizar(ctx, gasto_id, data)


@router.delete("/{gasto_id}", status_code=204)
def eliminar(gasto_id: int, ctx: Contexto = Depends(gestionar)):
    gasto_service.eliminar(ctx, gasto_id)
    return Response(status_code=204)
