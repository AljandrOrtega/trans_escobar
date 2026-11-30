from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import Contexto, autenticado, client_ip
from app.schemas.auth import CambiarPasswordIn, LoginIn, MeOut, TokenOut
from app.schemas.common import Mensaje
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/login", response_model=TokenOut, summary="UC-01 Iniciar sesión")
def login(data: LoginIn, request: Request, db: Session = Depends(get_db, scope="function")):
    return auth_service.login(db, data.usuario, data.password, client_ip(request))


@router.get("/me", response_model=MeOut, summary="Usuario actual, permisos y conductor vinculado")
def me(ctx: Contexto = Depends(autenticado)):
    return auth_service.sesion(ctx.db, ctx.usuario)


@router.post("/cambiar-password", response_model=Mensaje)
def cambiar_password(data: CambiarPasswordIn, ctx: Contexto = Depends(autenticado)):
    auth_service.cambiar_password(ctx, data.password_actual, data.password_nueva)
    return {"detail": "Contraseña actualizada"}
