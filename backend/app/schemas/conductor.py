from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models.enums import EstadoConductor
from app.schemas.common import Money, ORMModel


# Categorías de licencia profesional que maneja la empresa (mismas que ofrece el formulario)
CATEGORIAS_LICENCIA = {"B": "Transporte mediano", "C": "Transporte pesado", "T": "Maquinaria pesada"}


def validar_categoria(v: str | None) -> str | None:
    if v is None:
        return v
    v = v.strip().upper()
    if v not in CATEGORIAS_LICENCIA:
        raise ValueError("Categoría de licencia no válida: use " + ", ".join(CATEGORIAS_LICENCIA))
    return v


class ConductorBase(BaseModel):
    nombre_completo: str = Field(min_length=3, max_length=160)
    ci: str = Field(min_length=4, max_length=20, description="Con extensión, p. ej. 6348291 SC")
    telefono: str | None = Field(default=None, max_length=30)
    direccion: str | None = Field(default=None, max_length=200)
    licencia_numero: str | None = Field(default=None, max_length=30)
    licencia_categoria: str = Field(min_length=1, max_length=5, description="B = Mediano, C = Transporte pesado, T = Maquinaria")
    licencia_vencimiento: date
    sueldo_base: Decimal = Field(default=Decimal("0"), ge=0)
    comision_porcentaje: Decimal = Field(default=Decimal("0"), ge=0, le=100)

    @field_validator("licencia_categoria")
    @classmethod
    def _categoria(cls, v: str) -> str:
        return validar_categoria(v)


class ConductorCreate(ConductorBase):
    usuario_id: int | None = Field(default=None, description="Usuario con rol CHOFER para el portal")


class ConductorUpdate(BaseModel):
    nombre_completo: str | None = Field(default=None, min_length=3, max_length=160)
    ci: str | None = Field(default=None, min_length=4, max_length=20)
    telefono: str | None = Field(default=None, max_length=30)
    direccion: str | None = Field(default=None, max_length=200)
    licencia_numero: str | None = Field(default=None, max_length=30)
    licencia_categoria: str | None = Field(default=None, min_length=1, max_length=5)
    licencia_vencimiento: date | None = None
    estado: EstadoConductor | None = None
    sueldo_base: Decimal | None = Field(default=None, ge=0)
    comision_porcentaje: Decimal | None = Field(default=None, ge=0, le=100)
    usuario_id: int | None = None

    @field_validator("licencia_categoria")
    @classmethod
    def _categoria(cls, v: str | None) -> str | None:
        return validar_categoria(v)


class ConductorOut(ORMModel):
    id: int
    usuario_id: int | None
    nombre_completo: str
    ci: str
    telefono: str | None
    direccion: str | None
    licencia_numero: str | None
    licencia_categoria: str
    licencia_vencimiento: date
    estado: EstadoConductor
    sueldo_base: Money
    comision_porcentaje: Money
    # Calculados (RU-GER-11)
    licencia_vigente: bool = True
    dias_para_vencer_licencia: int = 0
    disponibilidad: str = "LIBRE"  # LIBRE | POR_VENCER | ASIGNADO | DESCANSO | INACTIVO | LICENCIA_VENCIDA
    viaje_activo_id: int | None = None


class PerfilChoferOut(BaseModel):
    conductor: ConductorOut
    alerta_licencia: str | None


class ResumenConductoresOut(BaseModel):
    total: int
    habilitados: int      # licencia vigente y libres
    por_vencer: int       # vence dentro de DIAS_ALERTA_LICENCIA
    bloqueados: int       # licencia vencida (RN-02)
    en_viaje: int
