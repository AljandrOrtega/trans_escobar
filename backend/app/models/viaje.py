from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import MONEY, PESO, Base, TimestampMixin, enum_col
from app.models.comercial import Cliente, Producto, Ruta
from app.models.conductor import Conductor
from app.models.enums import ConceptoFondo, EstadoViaje, FormaEntrega, TipoLectura
from app.models.flota import Vehiculo


class Viaje(Base, TimestampMixin):
    """Orden de despacho (RF-06). Ciclo:
    PROGRAMADO → EN_TRANSITO → CARGA_ENTREGADA → COMPLETADO (boleta) → LIQUIDADO
    """
    __tablename__ = "viajes"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str | None] = mapped_column(String(20), unique=True, index=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), index=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))
    ruta_id: Mapped[int] = mapped_column(ForeignKey("rutas.id"))
    tractocamion_id: Mapped[int] = mapped_column(ForeignKey("vehiculos.id"), index=True)
    semirremolque_id: Mapped[int | None] = mapped_column(ForeignKey("vehiculos.id"))
    conductor_id: Mapped[int] = mapped_column(ForeignKey("conductores.id"), index=True)

    estado: Mapped[EstadoViaje] = mapped_column(enum_col(EstadoViaje), default=EstadoViaje.PROGRAMADO, index=True)
    fecha_salida_programada: Mapped[date] = mapped_column(Date, index=True)
    fecha_llegada_estimada: Mapped[date | None] = mapped_column(Date)
    fecha_salida_real: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fecha_entrega: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # hito "Carga Entregada"
    fecha_cierre: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    toneladas_programadas: Mapped[Decimal | None] = mapped_column(PESO)
    odometro_inicial: Mapped[int | None] = mapped_column(Integer)
    odometro_final: Mapped[int | None] = mapped_column(Integer)
    observaciones: Mapped[str | None] = mapped_column(Text)
    creado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    cliente: Mapped[Cliente] = relationship()
    producto: Mapped[Producto] = relationship()
    ruta: Mapped[Ruta] = relationship()
    tractocamion: Mapped[Vehiculo] = relationship(foreign_keys=[tractocamion_id])
    semirremolque: Mapped[Vehiculo | None] = relationship(foreign_keys=[semirremolque_id])
    conductor: Mapped[Conductor] = relationship()
    fondos: Mapped[list["FondoViaje"]] = relationship(back_populates="viaje", cascade="all, delete-orphan",
                                                      order_by="FondoViaje.id")
    boleta: Mapped["BoletaDescarga | None"] = relationship(back_populates="viaje", uselist=False)
    incidencias: Mapped[list["IncidenciaViaje"]] = relationship(back_populates="viaje", order_by="IncidenciaViaje.id")

    @property
    def distancia_km(self) -> int | None:
        if self.odometro_inicial is None or self.odometro_final is None:
            return None
        return self.odometro_final - self.odometro_inicial

    @property
    def cliente_razon_social(self):
        return self.cliente.razon_social

    @property
    def producto_nombre(self):
        return self.producto.nombre

    @property
    def ruta_nombre(self):
        return self.ruta.nombre

    @property
    def origen(self):
        return self.ruta.origen

    @property
    def destino(self):
        return self.ruta.destino

    @property
    def tractocamion_placa(self):
        return self.tractocamion.placa

    @property
    def semirremolque_placa(self):
        return self.semirremolque.placa if self.semirremolque else None

    @property
    def conductor_nombre(self):
        return self.conductor.nombre_completo

    @property
    def toneladas_netas(self):
        return self.boleta.toneladas_netas if self.boleta else None

    @property
    def total_fondos(self) -> Decimal:
        return sum((f.monto for f in self.fondos), Decimal("0"))


class FondoViaje(Base, TimestampMixin):
    """Viáticos, peajes y combustible entregados al chofer (RU-ADM-03)."""
    __tablename__ = "fondos_viaje"

    id: Mapped[int] = mapped_column(primary_key=True)
    viaje_id: Mapped[int] = mapped_column(ForeignKey("viajes.id", ondelete="CASCADE"), index=True)
    concepto: Mapped[ConceptoFondo] = mapped_column(enum_col(ConceptoFondo))
    monto: Mapped[Decimal] = mapped_column(MONEY)
    forma_entrega: Mapped[FormaEntrega] = mapped_column(enum_col(FormaEntrega), default=FormaEntrega.EFECTIVO)
    fecha: Mapped[date] = mapped_column(Date)
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    viaje: Mapped[Viaje] = relationship(back_populates="fondos")


class LecturaOdometro(Base):
    """Historial de lecturas (RF-17, RU-ADM-04)."""
    __tablename__ = "lecturas_odometro"

    id: Mapped[int] = mapped_column(primary_key=True)
    vehiculo_id: Mapped[int] = mapped_column(ForeignKey("vehiculos.id"), index=True)
    viaje_id: Mapped[int | None] = mapped_column(ForeignKey("viajes.id"), index=True)
    tipo: Mapped[TipoLectura] = mapped_column(enum_col(TipoLectura))
    lectura: Mapped[int] = mapped_column(Integer)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))


class IncidenciaViaje(Base, TimestampMixin):
    """Imprevistos en carretera (RU-ADM-10)."""
    __tablename__ = "incidencias_viaje"

    id: Mapped[int] = mapped_column(primary_key=True)
    viaje_id: Mapped[int] = mapped_column(ForeignKey("viajes.id", ondelete="CASCADE"), index=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    tipo: Mapped[str] = mapped_column(String(60))
    descripcion: Mapped[str] = mapped_column(Text)
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    viaje: Mapped[Viaje] = relationship(back_populates="incidencias")


class BoletaDescarga(Base, TimestampMixin):
    """Boleta final de balanza en destino (RF-07). Peso neto = bruto − tara."""
    __tablename__ = "boletas_descarga"

    id: Mapped[int] = mapped_column(primary_key=True)
    viaje_id: Mapped[int] = mapped_column(ForeignKey("viajes.id"), unique=True)
    numero_boleta: Mapped[str] = mapped_column(String(40))
    fecha_emision: Mapped[date] = mapped_column(Date)
    peso_bruto_kg: Mapped[Decimal] = mapped_column(PESO)
    tara_kg: Mapped[Decimal] = mapped_column(PESO)
    peso_neto_kg: Mapped[Decimal] = mapped_column(PESO)
    peso_neto_origen_kg: Mapped[Decimal | None] = mapped_column(PESO)
    lugar_balanza: Mapped[str | None] = mapped_column(String(120))
    observaciones: Mapped[str | None] = mapped_column(Text)
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    viaje: Mapped[Viaje] = relationship(back_populates="boleta")

    @property
    def toneladas_netas(self) -> Decimal:
        return (self.peso_neto_kg / Decimal("1000")).quantize(Decimal("0.001"))

