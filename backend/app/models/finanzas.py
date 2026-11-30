from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import MONEY, Base, TimestampMixin, enum_col
from app.models.comercial import Cliente, Tarifa
from app.models.enums import (
    CategoriaGasto,
    EstadoFactura,
    EstadoLiquidacion,
    EstadoPeriodo,
    FormaPago,
    Moneda,
    RegularizacionSaldo,
)
from app.models.flota import Vehiculo
from app.models.viaje import Viaje


class PeriodoContable(Base, TimestampMixin):
    """Mes contable. RN-05: un mes CERRADO no admite registros ni cambios."""
    __tablename__ = "periodos_contables"
    __table_args__ = (UniqueConstraint("anio", "mes"),
                      CheckConstraint("mes BETWEEN 1 AND 12", name="mes_valido"))

    id: Mapped[int] = mapped_column(primary_key=True)
    anio: Mapped[int] = mapped_column(Integer)
    mes: Mapped[int] = mapped_column(Integer)
    estado: Mapped[EstadoPeriodo] = mapped_column(enum_col(EstadoPeriodo), default=EstadoPeriodo.ABIERTO)
    cerrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    cerrado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Parametro(Base, TimestampMixin):
    """Parámetros configurables del sistema (margen mínimo, días de alerta, meta mensual…)."""
    __tablename__ = "parametros"

    clave: Mapped[str] = mapped_column(String(60), primary_key=True)
    valor: Mapped[str] = mapped_column(String(200))
    descripcion: Mapped[str | None] = mapped_column(String(250))


class Gasto(Base, TimestampMixin):
    """Gasto de ruta / costo operativo (RF-14). Se carga al viaje y/o al camión."""
    __tablename__ = "gastos"

    id: Mapped[int] = mapped_column(primary_key=True)
    viaje_id: Mapped[int | None] = mapped_column(ForeignKey("viajes.id"), index=True)
    vehiculo_id: Mapped[int | None] = mapped_column(ForeignKey("vehiculos.id"), index=True)
    categoria: Mapped[CategoriaGasto] = mapped_column(enum_col(CategoriaGasto), index=True)
    monto: Mapped[Decimal] = mapped_column(MONEY)  # siempre en Bs (moneda base)
    # UC-13: si se registró en divisa, se guarda el monto original y el T.C. aplicado
    moneda: Mapped[Moneda] = mapped_column(enum_col(Moneda), default=Moneda.BOB, server_default="BOB")
    monto_original: Mapped[Decimal | None] = mapped_column(MONEY)
    tipo_cambio: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    fecha: Mapped[date] = mapped_column(Date, index=True)
    numero_comprobante: Mapped[str | None] = mapped_column(String(40))
    descripcion: Mapped[str | None] = mapped_column(String(300))
    litros: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # combustible (RU-GER-08)
    # True = el chofer lo pagó con los fondos entregados → entra en la conciliación de viáticos
    pagado_con_fondos: Mapped[bool] = mapped_column(default=True)
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    viaje: Mapped[Viaje | None] = relationship()
    vehiculo: Mapped[Vehiculo | None] = relationship()

    @property
    def viaje_codigo(self):
        return self.viaje.codigo if self.viaje else None

    @property
    def vehiculo_placa(self):
        return self.vehiculo.placa if self.vehiculo else None

class Liquidacion(Base, TimestampMixin):
    """Hoja de liquidación final del flete (RF-12, RF-26)."""
    __tablename__ = "liquidaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    viaje_id: Mapped[int] = mapped_column(ForeignKey("viajes.id"), unique=True)
    estado: Mapped[EstadoLiquidacion] = mapped_column(enum_col(EstadoLiquidacion), default=EstadoLiquidacion.BORRADOR)
    fecha_liquidacion: Mapped[date] = mapped_column(Date, index=True)

    # Flete
    toneladas_netas: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    tarifa_id: Mapped[int | None] = mapped_column(ForeignKey("tarifas.id"))
    precio_tonelada: Mapped[Decimal] = mapped_column(MONEY)
    moneda_tarifa: Mapped[Moneda] = mapped_column(enum_col(Moneda))
    tipo_cambio: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    subtotal_flete: Mapped[Decimal] = mapped_column(MONEY)          # en BOB
    descuento_merma: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    retenciones: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    detalle_retenciones: Mapped[str | None] = mapped_column(String(250))
    total_flete_neto: Mapped[Decimal] = mapped_column(MONEY)        # a cobrar al cliente

    # Conciliación de viáticos (chofer)
    total_fondos_entregados: Mapped[Decimal] = mapped_column(MONEY)
    total_gastos_rendidos: Mapped[Decimal] = mapped_column(MONEY)
    saldo_conductor: Mapped[Decimal] = mapped_column(MONEY)  # >0 chofer devuelve, <0 empresa reembolsa
    regularizacion_saldo: Mapped[RegularizacionSaldo] = mapped_column(enum_col(RegularizacionSaldo),
                                                                       default=RegularizacionSaldo.NINGUNA)

    # Rentabilidad del viaje
    total_gastos_viaje: Mapped[Decimal] = mapped_column(MONEY)
    comision_conductor: Mapped[Decimal] = mapped_column(MONEY)
    utilidad_viaje: Mapped[Decimal] = mapped_column(MONEY)
    margen_porcentaje: Mapped[Decimal] = mapped_column(Numeric(7, 2))

    observaciones: Mapped[str | None] = mapped_column(Text)
    generado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    cerrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    cerrado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    viaje: Mapped[Viaje] = relationship()
    tarifa: Mapped[Tarifa | None] = relationship()

    @property
    def viaje_codigo(self):
        return self.viaje.codigo

class Factura(Base, TimestampMixin):
    """Factura comercial emitida al cliente por un flete liquidado (RF-27)."""
    __tablename__ = "facturas"
    # Un viaje solo puede tener una factura vigente (las anuladas no cuentan)
    __table_args__ = (Index("uq_facturas_viaje_vigente", "viaje_id", unique=True,
                            postgresql_where=text("estado <> 'ANULADA'")),)

    id: Mapped[int] = mapped_column(primary_key=True)
    numero_factura: Mapped[str] = mapped_column(String(30), unique=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), index=True)
    viaje_id: Mapped[int] = mapped_column(ForeignKey("viajes.id"), index=True)
    nit: Mapped[str] = mapped_column(String(20))
    razon_social: Mapped[str] = mapped_column(String(150))
    fecha_emision: Mapped[date] = mapped_column(Date, index=True)
    concepto: Mapped[str] = mapped_column(String(250))
    monto: Mapped[Decimal] = mapped_column(MONEY)
    saldo_pendiente: Mapped[Decimal] = mapped_column(MONEY)
    estado: Mapped[EstadoFactura] = mapped_column(enum_col(EstadoFactura), default=EstadoFactura.PENDIENTE)
    fecha_cancelacion: Mapped[date | None] = mapped_column(Date)
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    cliente: Mapped[Cliente] = relationship()
    viaje: Mapped[Viaje] = relationship()
    pagos: Mapped[list["PagoCliente"]] = relationship(back_populates="factura", order_by="PagoCliente.fecha")

    @property
    def viaje_codigo(self):
        return self.viaje.codigo

class PagoCliente(Base, TimestampMixin):
    """Abono o pago recibido de un cliente (RU-CON-04)."""
    __tablename__ = "pagos_cliente"

    id: Mapped[int] = mapped_column(primary_key=True)
    factura_id: Mapped[int] = mapped_column(ForeignKey("facturas.id"), index=True)
    fecha: Mapped[date] = mapped_column(Date)
    monto: Mapped[Decimal] = mapped_column(MONEY)
    forma_pago: Mapped[FormaPago] = mapped_column(enum_col(FormaPago))
    referencia: Mapped[str | None] = mapped_column(String(80))
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    factura: Mapped[Factura] = relationship(back_populates="pagos")
