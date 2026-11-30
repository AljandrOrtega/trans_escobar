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

from app.models.base import MONEY, Base, TimestampMixin, enum_col
from app.models.enums import Moneda


class Cliente(Base, TimestampMixin):
    """Cliente corporativo (RF-05)."""
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(primary_key=True)
    razon_social: Mapped[str] = mapped_column(String(150), index=True)
    nit: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    telefono: Mapped[str | None] = mapped_column(String(30))
    direccion: Mapped[str | None] = mapped_column(String(200))
    contacto_nombre: Mapped[str | None] = mapped_column(String(120))
    contacto_email: Mapped[str | None] = mapped_column(String(150))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class Producto(Base, TimestampMixin):
    """Grano / producto transportado (soya, maíz, trigo...)."""
    __tablename__ = "productos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60), unique=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class Ruta(Base, TimestampMixin):
    __tablename__ = "rutas"
    __table_args__ = (UniqueConstraint("origen", "destino"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    origen: Mapped[str] = mapped_column(String(100))
    destino: Mapped[str] = mapped_column(String(100))
    distancia_km: Mapped[int | None] = mapped_column(Integer)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    @property
    def nombre(self) -> str:
        return f"{self.origen} → {self.destino}"


class Tarifa(Base, TimestampMixin):
    """Precio por tonelada según cliente + producto (+ ruta opcional). RF-25.
    Si ruta_id es NULL, es la tarifa general del cliente para ese producto."""
    __tablename__ = "tarifas"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), index=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))
    ruta_id: Mapped[int | None] = mapped_column(ForeignKey("rutas.id"))
    precio_tonelada: Mapped[Decimal] = mapped_column(MONEY)
    moneda: Mapped[Moneda] = mapped_column(enum_col(Moneda), default=Moneda.BOB)
    vigente_desde: Mapped[date] = mapped_column(Date)
    vigente_hasta: Mapped[date | None] = mapped_column(Date)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    cliente: Mapped[Cliente] = relationship()
    producto: Mapped[Producto] = relationship()
    ruta: Mapped[Ruta | None] = relationship()


    @property
    def cliente_razon_social(self):
        return self.cliente.razon_social

    @property
    def producto_nombre(self):
        return self.producto.nombre

    @property
    def ruta_nombre(self):
        return self.ruta.nombre if self.ruta else None


class TipoCambio(Base, TimestampMixin):
    """Historial de tipo de cambio a moneda local (RF-13)."""
    __tablename__ = "tipos_cambio"

    id: Mapped[int] = mapped_column(primary_key=True)
    moneda: Mapped[Moneda] = mapped_column(enum_col(Moneda))
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 4))  # 1 USD = valor BOB
    fecha_vigencia: Mapped[date] = mapped_column(Date)
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
