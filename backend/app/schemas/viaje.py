from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.models.enums import ConceptoFondo, EstadoViaje, FormaEntrega, TipoLectura
from app.schemas.common import Money, ORMModel


class FondoIn(BaseModel):
    concepto: ConceptoFondo
    monto: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    forma_entrega: FormaEntrega = FormaEntrega.EFECTIVO
    fecha: date | None = None


class FondoOut(ORMModel):
    id: int
    concepto: ConceptoFondo
    monto: Money
    forma_entrega: FormaEntrega
    fecha: date


class ViajeCreate(BaseModel):
    """Formulario de despacho (UC-06). La ruta puede indicarse por id o por texto origen/destino."""
    cliente_id: int
    producto_id: int
    ruta_id: int | None = None
    origen: str | None = Field(default=None, min_length=2, max_length=100)
    destino: str | None = Field(default=None, min_length=2, max_length=100)
    tractocamion_id: int = Field(description="Unidad única del viaje: tractocamión, volqueta o semirremolque")
    semirremolque_id: int | None = Field(default=None, description="Obsoleto: un viaje lleva una sola unidad; debe ir vacío")
    conductor_id: int
    fecha_salida_programada: date
    fecha_llegada_estimada: date | None = None
    toneladas_programadas: Decimal | None = Field(default=None, gt=0)
    observaciones: str | None = None
    fondos: list[FondoIn] = Field(default_factory=list, description="Viáticos, peajes y combustible entregados")

    @model_validator(mode="after")
    def _fechas(self):
        if self.ruta_id is None and not (self.origen and self.destino):
            raise ValueError("Indique la ruta: origen y destino")
        if self.fecha_llegada_estimada and self.fecha_llegada_estimada < self.fecha_salida_programada:
            raise ValueError("La fecha de llegada estimada no puede ser anterior a la salida")
        return self


class ViajeUpdate(BaseModel):
    """Reasignación / corrección antes de iniciar ruta (UC-06 alt. A)."""
    tractocamion_id: int | None = None
    semirremolque_id: int | None = None
    quitar_semirremolque: bool = False
    conductor_id: int | None = None
    fecha_salida_programada: date | None = None
    fecha_llegada_estimada: date | None = None
    toneladas_programadas: Decimal | None = Field(default=None, gt=0)
    observaciones: str | None = None


class AnularViajeIn(BaseModel):
    motivo: str = Field(min_length=3, max_length=300)


class LecturaOdometroIn(BaseModel):
    tipo: TipoLectura = Field(description="INICIO (inicio de ruta) o FIN (llegada a destino)")
    lectura: int = Field(ge=0)


class LecturaOdometroOut(ORMModel):
    id: int
    vehiculo_id: int
    viaje_id: int | None
    tipo: TipoLectura
    lectura: int
    fecha_hora: datetime


class IncidenciaIn(BaseModel):
    tipo: str = Field(min_length=2, max_length=60)
    descripcion: str = Field(min_length=3)


class IncidenciaOut(ORMModel):
    id: int
    viaje_id: int
    fecha_hora: datetime
    tipo: str
    descripcion: str


class BoletaIn(BaseModel):
    """UC-07. Si el chofer no reportó el odómetro final, se exige aquí.
    Si se envía `descuento_merma`, se genera además el borrador de liquidación (botón
    'Guardar Boleta y Pasar a Liquidación')."""
    numero_boleta: str = Field(min_length=1, max_length=40)
    fecha_emision: date
    peso_bruto_kg: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    tara_kg: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    peso_neto_origen_kg: Decimal | None = Field(default=None, gt=0)
    lugar_balanza: str | None = Field(default=None, max_length=120)
    observaciones: str | None = None
    odometro_inicial: int | None = Field(default=None, ge=0, description="Solo si el chofer no lo reportó")
    odometro_final: int | None = Field(default=None, ge=0, description="Obligatorio si el chofer no lo reportó")
    descuento_merma: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)

    @model_validator(mode="after")
    def _pesos(self):
        if self.tara_kg >= self.peso_bruto_kg:
            raise ValueError("La tara debe ser menor que el peso bruto")
        return self


class BoletaOut(ORMModel):
    id: int
    viaje_id: int
    numero_boleta: str
    fecha_emision: date
    peso_bruto_kg: Money
    tara_kg: Money
    peso_neto_kg: Money
    toneladas_netas: Money
    peso_neto_origen_kg: Money | None
    lugar_balanza: str | None
    observaciones: str | None


class ViajeListOut(ORMModel):
    """Fila de la planilla general de viajes (UC-10)."""
    id: int
    codigo: str | None
    estado: EstadoViaje
    cliente_id: int
    cliente_razon_social: str
    producto_nombre: str
    ruta_nombre: str
    origen: str
    destino: str
    tractocamion_placa: str
    semirremolque_placa: str | None
    conductor_id: int
    conductor_nombre: str
    fecha_salida_programada: date
    fecha_llegada_estimada: date | None
    fecha_salida_real: datetime | None
    fecha_entrega: datetime | None
    fecha_cierre: datetime | None
    toneladas_programadas: Money | None
    toneladas_netas: Money | None
    distancia_km: int | None
    total_fondos: Money


class ViajesPageOut(BaseModel):
    items: list[ViajeListOut]
    total: int
    page: int
    page_size: int
    toneladas_total: Money = Decimal("0")


class ViajeDetalleOut(ViajeListOut):
    producto_id: int
    ruta_id: int
    tractocamion_id: int
    semirremolque_id: int | None
    odometro_inicial: int | None
    odometro_final: int | None
    odometro_actual_tracto: int | None = None
    observaciones: str | None
    fondos: list[FondoOut]
    incidencias: list[IncidenciaOut]
    boleta: BoletaOut | None
    liquidacion_id: int | None = None


class LecturaResultadoOut(BaseModel):
    viaje: ViajeDetalleOut
    alerta_mantenimiento: bool
    detail: str
