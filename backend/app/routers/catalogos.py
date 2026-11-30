from fastapi import APIRouter, Depends

from app.core.deps import Contexto, autenticado, requiere
from app.core.permissions import P_CATALOGOS
from app.schemas.comercial import ProductoIn, ProductoOut, RutaIn, RutaOut
from app.services import comercial_service

router = APIRouter(tags=["Catálogos"])
gestionar = requiere(P_CATALOGOS)


@router.get("/productos", response_model=list[ProductoOut])
def productos(activo: bool | None = True, ctx: Contexto = Depends(autenticado)):
    return comercial_service.listar_productos(ctx.db, activo)


@router.post("/productos", response_model=ProductoOut, status_code=201)
def crear_producto(data: ProductoIn, ctx: Contexto = Depends(gestionar)):
    return comercial_service.guardar_producto(ctx, data)


@router.put("/productos/{producto_id}", response_model=ProductoOut)
def editar_producto(producto_id: int, data: ProductoIn, ctx: Contexto = Depends(gestionar)):
    return comercial_service.guardar_producto(ctx, data, producto_id)


@router.get("/rutas", response_model=list[RutaOut])
def rutas(activo: bool | None = True, q: str | None = None, ctx: Contexto = Depends(autenticado)):
    return comercial_service.listar_rutas(ctx.db, activo, q)


@router.post("/rutas", response_model=RutaOut, status_code=201)
def crear_ruta(data: RutaIn, ctx: Contexto = Depends(gestionar)):
    return comercial_service.guardar_ruta(ctx, data)


@router.put("/rutas/{ruta_id}", response_model=RutaOut)
def editar_ruta(ruta_id: int, data: RutaIn, ctx: Contexto = Depends(gestionar)):
    return comercial_service.guardar_ruta(ctx, data, ruta_id)
