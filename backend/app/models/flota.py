from datetime import date
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, enum_col
from app.models.enums import EstadoVehiculo, TipoComponente, TipoVehiculo


class Vehiculo(Base, TimestampMixin):
    """Tractocamión, semirremolque o volqueta (RF-03)."""
    __tablename__ = "vehiculos"

    id: Mapped[int] = mapped_column(primary_key=True)
    placa: Mapped[str] = mapped_column(String(15), unique=True, index=True)  # RN-03
    tipo: Mapped[TipoVehiculo] = mapped_column(enum_col(TipoVehiculo))
    marca: Mapped[str | None] = mapped_column(String(60))
    modelo: Mapped[str | None] = mapped_column(String(60))
    anio: Mapped[int | None] = mapped_column(Integer)
    color: Mapped[str | None] = mapped_column(String(40))
    capacidad_toneladas: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    odometro_actual: Mapped[int] = mapped_column(Integer, default=0)  # km acumulados
    estado: Mapped[EstadoVehiculo] = mapped_column(enum_col(EstadoVehiculo), default=EstadoVehiculo.DISPONIBLE)
    # Documentos legales (RU-GER-12)
    soat_vencimiento: Mapped[date | None] = mapped_column(Date)
    inspeccion_tecnica_vencimiento: Mapped[date | None] = mapped_column(Date)
    observaciones: Mapped[str | None] = mapped_column(String(500))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    componentes: Mapped[list["ComponenteVehiculo"]] = relationship(
        back_populates="vehiculo", cascade="all, delete-orphan", order_by="ComponenteVehiculo.id")


class ComponenteVehiculo(Base, TimestampMixin):
    """Componente con ciclo de mantenimiento por km (RF-19, RF-24)."""
    __tablename__ = "componentes_vehiculo"
    __table_args__ = (UniqueConstraint("vehiculo_id", "nombre"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    vehiculo_id: Mapped[int] = mapped_column(ForeignKey("vehiculos.id", ondelete="CASCADE"), index=True)
    tipo: Mapped[TipoComponente] = mapped_column(enum_col(TipoComponente))
    nombre: Mapped[str] = mapped_column(String(80))
    intervalo_km: Mapped[int] = mapped_column(Integer)
    odometro_ultimo_cambio: Mapped[int] = mapped_column(Integer, default=0)
    fecha_ultimo_cambio: Mapped[date | None] = mapped_column(Date)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    vehiculo: Mapped[Vehiculo] = relationship(back_populates="componentes")

    def km_uso(self, odometro_actual: int) -> int:
        return max(0, odometro_actual - self.odometro_ultimo_cambio)
