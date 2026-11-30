"""Dependencias de FastAPI: sesión de BD, usuario autenticado y control de permisos."""
import time
from collections.abc import Callable
from dataclasses import dataclass

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AuthError, ForbiddenError
from app.core.permissions import permisos_de
from app.core.security import decode_access_token
from app.models import Usuario

_bearer = HTTPBearer(auto_error=False)


@dataclass
class Contexto:
    """Todo lo que un servicio necesita para operar y auditar."""
    db: Session
    usuario: Usuario
    ip: str | None

    @property
    def permisos(self) -> set[str]:
        return permisos_de(self.usuario.rol)

    def puede(self, permiso: str) -> bool:
        return permiso in self.permisos


def client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


# Caché del usuario autenticado, solo para lecturas (GET): evita una ida y vuelta a la base en cada consulta.
# Las escrituras siempre leen el usuario de la base. Se invalida al modificar la cuenta (invalidar_usuario).
_USUARIO_TTL = 60.0
_usuarios: dict[int, tuple[Usuario, float]] = {}


def invalidar_usuario(user_id: int) -> None:
    _usuarios.pop(user_id, None)


def get_current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db, scope="function"),
) -> Usuario:
    if creds is None:
        raise AuthError("Debe iniciar sesión")
    try:
        payload = decode_access_token(creds.credentials)
    except jwt.ExpiredSignatureError:
        raise AuthError("La sesión expiró, vuelva a iniciar sesión", code="SESION_EXPIRADA") from None
    except jwt.PyJWTError:
        raise AuthError("Token inválido") from None
    user_id = int(payload["sub"])
    lectura = request.method == "GET"
    if lectura:
        guardado = _usuarios.get(user_id)
        if guardado and guardado[1] > time.monotonic():
            return guardado[0]
    user = db.get(Usuario, user_id)
    if user is None or not user.activo:
        invalidar_usuario(user_id)
        raise AuthError("La cuenta no existe o está desactivada")
    if lectura:
        _usuarios[user_id] = (user, time.monotonic() + _USUARIO_TTL)
    else:
        invalidar_usuario(user_id)  # una escritura puede cambiar la cuenta (p. ej. ultimo_acceso o la clave)
    return user


def requiere(*permisos: str) -> Callable[..., Contexto]:
    """Uso: ctx: Contexto = Depends(requiere(P_FLOTA))  — basta con tener UNO de los permisos."""

    def _dep(request: Request, user: Usuario = Depends(get_current_user), db: Session = Depends(get_db, scope="function")) -> Contexto:
        if permisos and not (set(permisos) & permisos_de(user.rol)):
            raise ForbiddenError("No tiene permiso para realizar esta operación")
        return Contexto(db=db, usuario=user, ip=client_ip(request))

    return _dep


autenticado = requiere()
