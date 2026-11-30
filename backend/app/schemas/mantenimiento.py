from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import AccionComponente, EstadoOrdenTrabajo, TipoMantenimiento
from app.schemas.common import Money, ORMModel


class ComponenteIntervenidoIn(BaseModel):
    componente_id: int
    accion: AccionComponente = AccionComponente.SUSTITUCION


class CierreOrdenIn(BaseModel):
    fecha_salida: date | None = None
    costo_repuestos: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    costo_mano_obra: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    numero_factura_taller: str | None = Field(default=None, max_length=40)
    descripcion: str | None = None
    componentes: list[ComponenteIntervenidoIn] = Field(default_factory=list)


class OrdenTrabajoCreate(BaseModel):
    vehiculo_id: int
    tipo: TipoMantenimiento
    taller_proveedor: str = Field(min_length=2, max_length=120)
    descripcion: str = Field(min_length=3)
    fecha_ingreso: date
    odometro: int | None = Field(default=None, ge=0)
    # Si se envía `cierre`, la OT se registra y se cierra en un solo paso (servicio ya ejecutado)
    cierre: CierreOrdenIn | None = None


class OTComponenteOut(ORMModel):
    componente_id: int
    componente_nombre: str
    accion: AccionComponente
    km_uso_al_cambio: int | None


class OrdenTrabajoOut(ORMModel):
    id: int
    codigo: str | None
    vehiculo_id: int
    vehiculo_placa: str
    tipo: TipoMantenimiento
    estado: EstadoOrdenTrabajo
    taller_proveedor: str
    descripcion: str
    fecha_ingreso: date
    fecha_salida: date | None
    odometro: int | None
    costo_repuestos: Money
    costo_mano_obra: Money
    costo_total: Money
    numero_factura_taller: str | None
    componentes: list[OTComponenteOut] = []


class AlertaComponenteOut(BaseModel):
    componente_id: int
    componente: str
    tipo: str
    intervalo_km: int
    km_uso: int
    km_restantes: int
    porcentaje_uso: float
    nivel: str  # PROXIMO | VENCIDO


class UltimoServicioOut(BaseModel):
    orden_id: int
    codigo: str | None
    fecha: date
    odometro: int | None


class AlertaMantenimientoOut(BaseModel):
    vehiculo_id: int
    placa: str
    tipo_vehiculo: str
    marca: str | None = None
    modelo: str | None = None
    anio: int | None = None
    estado: str
    odometro_actual: int
    nivel: str
    km_umbral: int                 # odómetro en que vence el componente más crítico
    km_diferencia: int             # > 0 km excedidos; < 0 km restantes
    servicio_recomendado: str
    ultimo_servicio: UltimoServicioOut | None = None
    componentes: list[AlertaComponenteOut]


class ResumenAlertasOut(BaseModel):
    criticas: int
    proximas: int
    seguras: int
