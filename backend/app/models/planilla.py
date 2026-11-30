from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import MONEY, Base, TimestampMixin, enum_col
from app.models.conductor import Conductor
from app.models.enums import EstadoPlanilla


class PlanillaSueldos(Base, TimestampMixin):
    """Planilla mensual de sueldos y viáticos de conductores (RF-15)."""
    __tablename__ = "planillas_sueldos"
    __table_args__ = (UniqueConstraint("anio", "mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    anio: Mapped[int] = mapped_column(Integer)
    mes: Mapped[int] = mapped_column(Integer)
    estado: Mapped[EstadoPlanilla] = mapped_column(enum_col(EstadoPlanilla), default=EstadoPlanilla.BORRADOR)
    generado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    aprobado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    aprobado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    pagado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    pagado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    detalles: Mapped[list["PlanillaDetalle"]] = relationship(back_populates="planilla", cascade="all, delete-orphan",
                                                             order_by="PlanillaDetalle.id")


class PlanillaDetalle(Base):
    __tablename__ = "planilla_detalles"
    __table_args__ = (UniqueConstraint("planilla_id", "conductor_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    planilla_id: Mapped[int] = mapped_column(ForeignKey("planillas_sueldos.id", ondelete="CASCADE"), index=True)
    conductor_id: Mapped[int] = mapped_column(ForeignKey("conductores.id"))
    cantidad_viajes: Mapped[int] = mapped_column(Integer, default=0)
    total_flete_neto: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    sueldo_base: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    comisiones: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    bonificaciones: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    descuentos: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    # + reembolsos de viáticos a favor del chofer / − saldos que debe devolver (regularización PLANILLA)
    ajuste_viaticos: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    liquido_pagable: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    observaciones: Mapped[str | None] = mapped_column(String(300))
    # Aprobación del pago por chofer (diseño UC-15); con todos aprobados la planilla pasa a "Pendiente de pago"
    aprobado: Mapped[bool] = mapped_column(default=False, server_default="false")

    planilla: Mapped[PlanillaSueldos] = relationship(back_populates="detalles")
    conductor: Mapped[Conductor] = relationship()

    @property
    def conductor_nombre(self):
        return self.conductor.nombre_completo

    @property
    def conductor_ci(self):
        return self.conductor.ci

    @property
    def conductor_categoria(self):
        return self.conductor.licencia_categoria

    @property
    def bonificaciones_total(self) -> Decimal:
        """Bonificaciones + reembolsos de viáticos a favor del chofer."""
        return self.bonificaciones + max(self.ajuste_viaticos, Decimal("0"))

    @property
    def descuentos_total(self) -> Decimal:
        """Descuentos + viáticos no rendidos que el chofer debe devolver."""
        return self.descuentos + max(-self.ajuste_viaticos, Decimal("0"))

    @property
    def total_ganado(self) -> Decimal:
        return self.sueldo_base + self.comisiones + self.bonificaciones

    def recalcular(self) -> None:
        self.liquido_pagable = self.total_ganado - self.descuentos + self.ajuste_viaticos
