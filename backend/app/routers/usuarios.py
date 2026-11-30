from fastapi import APIRouter, Depends

from app.core.deps import Contexto, requiere
from app.core.permissions import P_USUARIOS, PERMISOS_POR_ROL
from app.models import Usuario
from app.models.enums import Rol
from app.repositories.base import get_or_404
from app.routers._utils import Paginacion, paginacion
from app.schemas.common import Mensaje, Page
from app.schemas.usuario import (
    ResetPasswordIn,
    RolOut,
    UsuarioCreate,
    UsuarioOut,
    UsuarioUpdate,
)
from app.services import usuario_service

router = APIRouter(prefix="/usuarios", tags=["Usuarios y roles"])
gestionar = requiere(P_USUARIOS)


@router.get("/roles", response_model=list[RolOut], summary="Matriz de permisos por rol")
def roles(_: Contexto = Depends(gestionar)):
    return [{"rol": r, "permisos": sorted(p)} for r, p in PERMISOS_POR_ROL.items()]


@router.get("", response_model=Page[UsuarioOut])
def listar(q: str | None = None, rol: Rol | None = None, activo: bool | None = None,
           pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(gestionar)):
    return usuario_service.listar(ctx, q=q, rol=rol, activo=activo, page=pag.page, page_size=pag.page_size)


@router.post("", response_model=UsuarioOut, status_code=201)
def crear(data: UsuarioCreate, ctx: Contexto = Depends(gestionar)):
    return usuario_service.crear(ctx, data)


@router.get("/{usuario_id}", response_model=UsuarioOut)
def obtener(usuario_id: int, ctx: Contexto = Depends(gestionar)):
    return get_or_404(ctx.db, Usuario, usuario_id, "Usuario")


@router.patch("/{usuario_id}", response_model=UsuarioOut)
def actualizar(usuario_id: int, data: UsuarioUpdate, ctx: Contexto = Depends(gestionar)):
    return usuario_service.actualizar(ctx, usuario_id, data)


@router.post("/{usuario_id}/reset-password", response_model=Mensaje)
def reset_password(usuario_id: int, data: ResetPasswordIn, ctx: Contexto = Depends(gestionar)):
    usuario_service.resetear_password(ctx, usuario_id, data.password_nueva)
    return {"detail": "Contraseña restablecida"}
