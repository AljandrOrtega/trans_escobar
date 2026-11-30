from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.core.timeutils import hoy
from app.models.enums import EstadoVehiculo, TipoComponente, TipoVehiculo
from app.schemas.common import Money, ORMModel


class ComponenteIn(BaseModel):
    tipo: TipoComponente
    nombre: str = Field(min_length=2, max_length=80)
    intervalo_km: int = Field(gt=0)
    odometro_ultimo_cambio: int | None = Field(default=None, ge=0, description="Por defecto, el odómetro actual")
    fecha_ultimo_cambio: date | None = None


class ComponenteUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=80)
    intervalo_km: int | None = Field(default=None, gt=0)
    activo: bool | None = None


class ComponenteOut(ORMModel):
    id: int
    tipo: TipoComponente
    nombre: str
    intervalo_km: int
    odometro_ultimo_cambio: int
    fecha_ultimo_cambio: date | None
    activo: bool
    km_uso: int = 0
    km_restantes: int = 0
    porcentaje_uso: float = 0
    nivel_alerta: str = "OK"  # OK | PROXIMO | VENCIDO


# Límites de plausibilidad: evitan errores de tipeo (p. ej. 999.999 t o el año 2099)
CAPACIDAD_MAXIMA = Decimal("80")       # toneladas: ningún tractocamión/semirremolque carga más
ODOMETRO_MAXIMO = 5_000_000            # km


def validar_anio(v: int | None) -> int | None:
    if v is not None and v > hoy().year + 1:
        raise ValueError(f"El año no puede ser posterior a {hoy().year + 1}")
    return v


class VehiculoBase(BaseModel):
    placa: str = Field(min_length=4, max_length=15)
    tipo: TipoVehiculo
    marca: str | None = Field(default=None, max_length=60)
    modelo: str | None = Field(default=None, max_length=60)
    anio: int | None = Field(default=None, ge=1950)
    color: str | None = Field(default=None, max_length=40)
    capacidad_toneladas: Decimal | None = Field(default=None, gt=0, le=CAPACIDAD_MAXIMA, max_digits=8, decimal_places=2)
    soat_vencimiento: date | None = None
    inspeccion_tecnica_vencimiento: date | None = None
    observaciones: str | None = Field(default=None, max_length=500)

    @field_validator("placa")
    @classmethod
    def _normalizar_placa(cls, v: str) -> str:
        v = v.strip().upper().replace(" ", "")
        if not v.replace("-", "").isalnum():
            raise ValueError("La placa debe ser alfanumérica")
        return v

    @field_validator("anio")
    @classmethod
    def _anio_valido(cls, v: int | None) -> int | None:
        return validar_anio(v)


class VehiculoCreate(VehiculoBase):
    # UC-03 paso 4: placa, marca, modelo, capacidad, color y odómetro inicial son obligatorios
    marca: str = Field(min_length=1, max_length=60)
    modelo: str = Field(min_length=1, max_length=60)
    color: str = Field(min_length=1, max_length=40)
    capacidad_toneladas: Decimal = Field(gt=0, le=CAPACIDAD_MAXIMA, max_digits=8, decimal_places=2)
    odometro_actual: int = Field(default=0, ge=0, le=ODOMETRO_MAXIMO)
    estado: EstadoVehiculo = Field(default=EstadoVehiculo.DISPONIBLE,
                                   description="Estado inicial: Disponible, En taller o Fuera de servicio")
    componentes: list[ComponenteIn] = Field(default_factory=list,
                                            description="Si se omite, se crean los componentes por defecto del tipo")


    @field_validator("estado")
    @classmethod
    def _estado_inicial(cls, v: EstadoVehiculo) -> EstadoVehiculo:
        if v in (EstadoVehiculo.EN_VIAJE, EstadoVehiculo.MANTENIMIENTO_PENDIENTE):
            raise ValueError("Ese estado lo asigna el sistema automáticamente")
        return v


class ResumenFlotaOut(BaseModel):
    total: int
    disponibles: int
    en_viaje: int
    en_taller: int          # en taller + mantenimiento pendiente (bloqueados para despacho)
    fuera_de_servicio: int


class VehiculoUpdate(BaseModel):
    # Mismos límites que al registrar: marca, modelo y color siguen siendo obligatorios (no se pueden vaciar)
    placa: str | None = Field(default=None, min_length=4, max_length=15)
    marca: str | None = Field(default=None, min_length=1, max_length=60)
    modelo: str | None = Field(default=None, min_length=1, max_length=60)
    anio: int | None = Field(default=None, ge=1950)
    color: str | None = Field(default=None, min_length=1, max_length=40)
    capacidad_toneladas: Decimal | None = Field(default=None, gt=0, le=CAPACIDAD_MAXIMA, max_digits=8, decimal_places=2)
    soat_vencimiento: date | None = None
    inspeccion_tecnica_vencimiento: date | None = None
    observaciones: str | None = Field(default=None, max_length=500)
    activo: bool | None = None

    @field_validator("placa")
    @classmethod
    def _normalizar_placa(cls, v: str | None) -> str | None:
        return VehiculoBase._normalizar_placa(v) if v else v

    @field_validator("anio")
    @classmethod
    def _anio_valido(cls, v: int | None) -> int | None:
        return validar_anio(v)


class CambioEstadoVehiculoIn(BaseModel):
    estado: EstadoVehiculo
    motivo: str | None = Field(default=None, max_length=300)


class VehiculoOut(ORMModel):
    id: int
    placa: str
    tipo: TipoVehiculo
    marca: str | None
    modelo: str | None
    anio: int | None
    color: str | None
    capacidad_toneladas: Money | None
    odometro_actual: int
    estado: EstadoVehiculo
    soat_vencimiento: date | None
    inspeccion_tecnica_vencimiento: date | None
    observaciones: str | None
    activo: bool


class VehiculoDetalleOut(VehiculoOut):
    componentes: list[ComponenteOut] = []
    alerta_mantenimiento: bool = False
