from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import Rol
from app.schemas.common import ORMModel


class LoginIn(BaseModel):
    usuario: str = Field(min_length=1, description="Nombre de usuario o correo electrónico")
    password: str = Field(min_length=1)


class UsuarioSesion(ORMModel):
    id: int
    nombre_completo: str
    username: str
    email: str | None
    rol: Rol
    modulos: list[str]
    ultimo_acceso: datetime | None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    usuario: UsuarioSesion
    permisos: list[str]
    conductor_id: int | None = None


class MeOut(BaseModel):
    usuario: UsuarioSesion
    permisos: list[str]
    conductor_id: int | None = None


class CambiarPasswordIn(BaseModel):
    password_actual: str
    password_nueva: str = Field(min_length=8)
