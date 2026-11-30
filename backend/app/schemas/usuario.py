from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import Rol
from app.schemas.common import ORMModel


class UsuarioBase(BaseModel):
    nombre_completo: str = Field(min_length=3, max_length=150)
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9._-]+$")
    email: str | None = Field(default=None, max_length=150, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    telefono: str | None = Field(default=None, max_length=30)
    rol: Rol


class UsuarioCreate(UsuarioBase):
    password: str = Field(min_length=8)


class UsuarioUpdate(BaseModel):
    nombre_completo: str | None = Field(default=None, min_length=3, max_length=150)
    email: str | None = Field(default=None, max_length=150, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    telefono: str | None = Field(default=None, max_length=30)
    rol: Rol | None = None
    activo: bool | None = None


class ResetPasswordIn(BaseModel):
    password_nueva: str = Field(min_length=8)


class UsuarioOut(ORMModel):
    id: int
    nombre_completo: str
    username: str
    email: str | None
    telefono: str | None
    rol: Rol
    modulos: list[str]
    activo: bool
    ultimo_acceso: datetime | None
    created_at: datetime


class RolOut(BaseModel):
    rol: Rol
    permisos: list[str]
