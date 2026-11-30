from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models.enums import Moneda
from app.schemas.common import Money, ORMModel


class ClienteBase(BaseModel):
    razon_social: str = Field(min_length=2, max_length=150)
    nit: str = Field(min_length=5, max_length=20)
    telefono: str | None = Field(default=None, max_length=30)
    direccion: str | None = Field(default=None, max_length=200)
    contacto_nombre: str | None = Field(default=None, max_length=120)
    contacto_email: str | None = Field(default=None, max_length=150)

    @field_validator("nit")
    @classmethod
    def _nit_numerico(cls, v: str) -> str:
        v = v.strip()
        if not v.isdigit():
            raise ValueError("El NIT debe contener solo dígitos")
        return v


class ClienteCreate(ClienteBase):
    pass


class ClienteUpdate(BaseModel):
    razon_social: str | None = Field(default=None, min_length=2, max_length=150)
    nit: str | None = Field(default=None, min_length=5, max_length=20)  # UC-05 E1: NIT incompleto
    telefono: str | None = Field(default=None, max_length=30)
    direccion: str | None = Field(default=None, max_length=200)
    contacto_nombre: str | None = Field(default=None, max_length=120)
    contacto_email: str | None = Field(default=None, max_length=150)
    activo: bool | None = None

    @field_validator("nit")
    @classmethod
    def _nit_numerico(cls, v: str | None) -> str | None:
        return ClienteBase._nit_numerico(v) if v is not None else v


class ClienteOut(ORMModel):
    id: int
    razon_social: str
    nit: str
    telefono: str | None
    direccion: str | None
    contacto_nombre: str | None
    contacto_email: str | None
    activo: bool


class TarifaPrincipalOut(BaseModel):
    tarifa_id: int
    producto_id: int
    producto_nombre: str
    precio_tonelada: Money
    moneda: Moneda
    ruta_nombre: str | None
    ruta_origen: str | None
    ruta_destino: str | None


class ClienteListadoOut(ClienteOut):
    """Fila de la tabla de UC-05: cliente + su tarifa vigente principal."""
    tarifa_principal: TarifaPrincipalOut | None = None
    tarifas_vigentes: int = 0


class ClienteAltaComercialIn(ClienteBase):
    """Formulario 'Nuevo cliente / Tarifa' (UC-05 + UC-25 en una sola transacción)."""
    telefono: str = Field(min_length=6, max_length=30)
    direccion: str = Field(min_length=3, max_length=200)
    producto_id: int
    precio_tonelada: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    moneda: Moneda = Moneda.BOB
    origen: str = Field(min_length=2, max_length=100)
    destino: str = Field(min_length=2, max_length=100)
    vigente_desde: date


class ResumenClientesOut(BaseModel):
    activos: int
    rentables: int            # clientes con utilidad acumulada > 0 (RU-GER-06)
    granos_con_tarifa: int    # productos con al menos una tarifa vigente
    tarifas_vigentes: int


class ProductoIn(BaseModel):
    nombre: str = Field(min_length=2, max_length=60)
    activo: bool = True


class ProductoOut(ORMModel):
    id: int
    nombre: str
    activo: bool


class RutaIn(BaseModel):
    origen: str = Field(min_length=2, max_length=100)
    destino: str = Field(min_length=2, max_length=100)
    distancia_km: int | None = Field(default=None, gt=0)
    activo: bool = True


class RutaOut(ORMModel):
    id: int
    origen: str
    destino: str
    nombre: str
    distancia_km: int | None
    activo: bool


class TarifaCreate(BaseModel):
    cliente_id: int
    producto_id: int
    ruta_id: int | None = Field(default=None, description="NULL = tarifa general del cliente para el producto")
    precio_tonelada: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    moneda: Moneda = Moneda.BOB
    vigente_desde: date


class TarifaAjusteIn(BaseModel):
    precio_tonelada: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    vigente_desde: date


class TarifaOut(ORMModel):
    id: int
    cliente_id: int
    cliente_razon_social: str
    producto_id: int
    producto_nombre: str
    ruta_id: int | None
    ruta_nombre: str | None
    precio_tonelada: Money
    moneda: Moneda
    vigente_desde: date
    vigente_hasta: date | None
    activo: bool


class TipoCambioIn(BaseModel):
    moneda: Moneda = Moneda.USD
    valor: Decimal = Field(gt=0, max_digits=12, decimal_places=4)
    fecha_vigencia: date | None = None


class TipoCambioOut(ORMModel):
    id: int
    moneda: Moneda
    valor: Money
    fecha_vigencia: date
