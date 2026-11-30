from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import MONEY, Base, TimestampMixin, enum_col
from app.models.enums import AccionComponente, EstadoOrdenTrabajo, TipoMantenimiento
from app.models.flota import ComponenteVehiculo, Vehiculo


class OrdenTrabajo(Base, TimestampMixin):
    """Orden de trabajo de taller (RF-20)."""
    __tablename__ = "ordenes_trabajo"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str | None] = mapped_column(String(20), unique=True)
    vehiculo_id: Mapped[int] = mapped_column(ForeignKey("vehiculos.id"), index=True)
    tipo: Mapped[TipoMantenimiento] = mapped_column(enum_col(TipoMantenimiento))
    estado: Mapped[EstadoOrdenTrabajo] = mapped_column(enum_col(EstadoOrdenTrabajo), default=EstadoOrdenTrabajo.ABIERTA)
    taller_proveedor: Mapped[str] = mapped_column(String(120), index=True)
    descripcion: Mapped[str] = mapped_column(Text)
    fecha_ingreso: Mapped[date] = mapped_column(Date, index=True)
    fecha_salida: Mapped[date | None] = mapped_column(Date)
    odometro: Mapped[int | None] = mapped_column(Integer)
    costo_repuestos: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    costo_mano_obra: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    numero_factura_taller: Mapped[str | None] = mapped_column(String(40))
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    vehiculo: Mapped[Vehiculo] = relationship()
    componentes: Mapped[list["OrdenTrabajoComponente"]] = relationship(back_populates="orden",
                                                                       cascade="all, delete-orphan")

    @property
    def vehiculo_placa(self):
        return self.vehiculo.placa
    @property
    def costo_total(self) -> Decimal:
        return (self.costo_repuestos or Decimal("0")) + (self.costo_mano_obra or Decimal("0"))


class OrdenTrabajoComponente(Base):
    """Componentes intervenidos en la OT; dispara el reinicio de contador (UC-24)."""
    __tablename__ = "orden_trabajo_componentes"

    id: Mapped[int] = mapped_column(primary_key=True)
    orden_id: Mapped[int] = mapped_column(ForeignKey("ordenes_trabajo.id", ondelete="CASCADE"), index=True)
    componente_id: Mapped[int] = mapped_column(ForeignKey("componentes_vehiculo.id"))
    accion: Mapped[AccionComponente] = mapped_column(enum_col(AccionComponente), default=AccionComponente.SUSTITUCION)
    km_uso_al_cambio: Mapped[int | None] = mapped_column(Integer)

    orden: Mapped[OrdenTrabajo] = relationship(back_populates="componentes")
    componente: Mapped[ComponenteVehiculo] = relationship()

    @property
    def componente_nombre(self):
        return self.componente.nombre
