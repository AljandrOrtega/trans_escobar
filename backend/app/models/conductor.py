from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import MONEY, Base, TimestampMixin, enum_col
from app.models.enums import EstadoConductor
from app.models.usuario import Usuario


class Conductor(Base, TimestampMixin):
    """Chofer (RF-04). Se vincula opcionalmente a un usuario con rol CHOFER para el portal."""
    __tablename__ = "conductores"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"), unique=True)
    nombre_completo: Mapped[str] = mapped_column(String(160))
    ci: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    telefono: Mapped[str | None] = mapped_column(String(30))
    direccion: Mapped[str | None] = mapped_column(String(200))
    licencia_numero: Mapped[str | None] = mapped_column(String(30))
    licencia_categoria: Mapped[str] = mapped_column(String(5))
    licencia_vencimiento: Mapped[date] = mapped_column(Date)
    estado: Mapped[EstadoConductor] = mapped_column(enum_col(EstadoConductor), default=EstadoConductor.ACTIVO)
    # Remuneración (RF-15): sueldo fijo mensual + % sobre el flete neto de sus viajes liquidados
    sueldo_base: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    comision_porcentaje: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0"))

    usuario: Mapped[Usuario | None] = relationship()
