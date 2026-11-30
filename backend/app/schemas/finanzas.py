from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.models.enums import (
    CategoriaGasto,
    EstadoFactura,
    EstadoLiquidacion,
    EstadoPeriodo,
    FormaPago,
    Moneda,
    RegularizacionSaldo,
)
from app.schemas.common import Money, ORMModel


# ---------- Periodos contables (RN-05) ----------
class PeriodoOut(ORMModel):
    id: int
    anio: int
    mes: int
    estado: EstadoPeriodo
    cerrado_en: datetime | None


class ValidarFechaOut(BaseModel):
    fecha: date
    valida: bool
    motivo: str | None = None


# ---------- Parámetros ----------
class ParametroOut(ORMModel):
    clave: str
    valor: str
    descripcion: str | None


class ParametroIn(BaseModel):
    valor: str = Field(min_length=1, max_length=200)


# ---------- Gastos (UC-14) ----------
class GastoCreate(BaseModel):
    viaje_id: int | None = None
    vehiculo_id: int | None = None
    categoria: CategoriaGasto
    monto: Decimal = Field(gt=0, max_digits=14, decimal_places=2, description="En la moneda indicada")
    moneda: Moneda = Field(default=Moneda.BOB, description="USD se convierte a Bs con el tipo de cambio vigente")
    fecha: date | None = Field(default=None, description="Por defecto, hoy")
    numero_comprobante: str | None = Field(default=None, max_length=40)
    descripcion: str | None = Field(default=None, max_length=300)
    litros: Decimal | None = Field(default=None, gt=0)
    pagado_con_fondos: bool = Field(default=True, description="Pagado por el chofer con los fondos del viaje")

    @model_validator(mode="after")
    def _destino(self):
        if self.viaje_id is None and self.vehiculo_id is None:
            raise ValueError("El gasto debe vincularse a un viaje o a un camión")
        return self


class GastoUpdate(BaseModel):
    categoria: CategoriaGasto | None = None
    monto: Decimal | None = Field(default=None, gt=0)
    fecha: date | None = None
    numero_comprobante: str | None = Field(default=None, max_length=40)
    descripcion: str | None = Field(default=None, max_length=300)
    litros: Decimal | None = Field(default=None, gt=0)
    pagado_con_fondos: bool | None = None


class GastoOut(ORMModel):
    id: int
    viaje_id: int | None
    viaje_codigo: str | None = None
    vehiculo_id: int | None
    vehiculo_placa: str | None = None
    categoria: CategoriaGasto
    monto: Money
    moneda: Moneda = Moneda.BOB
    monto_original: Money | None = None
    tipo_cambio: Money | None = None
    fecha: date
    numero_comprobante: str | None
    descripcion: str | None
    litros: Money | None
    pagado_con_fondos: bool
    estado: str = "REGISTRADO"  # REGISTRADO | VERIFICADO (liquidación en borrador) | CONCILIADO (liquidación cerrada)


class ResumenGastosOut(BaseModel):
    total: Money
    combustible: Money
    peajes_viaticos: Money
    cantidad: int
    tipo_cambio_usd: Money | None


# ---------- Liquidaciones (UC-12, UC-13, UC-26) ----------
class LiquidacionIn(BaseModel):
    fecha_liquidacion: date | None = None
    descuento_merma: Decimal = Field(default=Decimal("0"), ge=0, description="Valor indicado por el cliente")
    retenciones: Decimal = Field(default=Decimal("0"), ge=0)
    detalle_retenciones: str | None = Field(default=None, max_length=250)
    regularizacion_saldo: RegularizacionSaldo | None = Field(
        default=None, description="Cómo se regulariza la diferencia de viáticos; por defecto PLANILLA si hay saldo")
    observaciones: str | None = None


class LiquidacionOut(ORMModel):
    id: int | None = None
    viaje_id: int
    viaje_codigo: str | None = None
    estado: EstadoLiquidacion | None = None
    fecha_liquidacion: date
    toneladas_netas: Money
    tarifa_id: int | None
    precio_tonelada: Money
    moneda_tarifa: Moneda
    tipo_cambio: Money | None
    subtotal_flete: Money
    descuento_merma: Money
    retenciones: Money
    detalle_retenciones: str | None
    total_flete_neto: Money
    total_fondos_entregados: Money
    total_gastos_rendidos: Money
    saldo_conductor: Money
    regularizacion_saldo: RegularizacionSaldo
    total_gastos_viaje: Money
    comision_conductor: Money
    utilidad_viaje: Money
    margen_porcentaje: Money
    margen_bajo: bool = False
    observaciones: str | None = None
    cerrado_en: datetime | None = None


class ReabrirIn(BaseModel):
    motivo: str = Field(min_length=5, max_length=300)


# ---------- Facturación y cuentas por cobrar (UC-27) ----------
class FacturaCreate(BaseModel):
    viaje_id: int
    numero_factura: str = Field(min_length=1, max_length=30)
    nit: str = Field(min_length=5, max_length=20)
    fecha_emision: date
    monto: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    concepto: str | None = Field(default=None, max_length=250)


class PagoIn(BaseModel):
    fecha: date
    monto: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    forma_pago: FormaPago
    referencia: str | None = Field(default=None, max_length=80)


class PagoOut(ORMModel):
    id: int
    factura_id: int
    fecha: date
    monto: Money
    forma_pago: FormaPago
    referencia: str | None


class FacturaOut(ORMModel):
    id: int
    numero_factura: str
    cliente_id: int
    viaje_id: int
    viaje_codigo: str | None = None
    nit: str
    razon_social: str
    fecha_emision: date
    concepto: str
    monto: Money
    saldo_pendiente: Money
    estado: EstadoFactura
    fecha_cancelacion: date | None


class FacturaDetalleOut(FacturaOut):
    pagos: list[PagoOut]


class AnularFacturaIn(BaseModel):
    motivo: str = Field(min_length=5, max_length=300)


class LiquidacionCreate(LiquidacionIn):
    viaje_id: int
