from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, enum_col
from app.models.enums import AccionAuditoria


class Auditoria(Base):
    """Bitácora inalterable de operaciones críticas (RF-23, RU-SIS-03, RNF-06)."""
    __tablename__ = "auditoria"

    id: Mapped[int] = mapped_column(primary_key=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"), index=True)
    username: Mapped[str | None] = mapped_column(String(50))
    rol: Mapped[str | None] = mapped_column(String(30))
    ip: Mapped[str | None] = mapped_column(String(64))
    modulo: Mapped[str] = mapped_column(String(40), index=True)
    accion: Mapped[AccionAuditoria] = mapped_column(enum_col(AccionAuditoria), index=True)
    entidad: Mapped[str | None] = mapped_column(String(40))
    entidad_id: Mapped[str | None] = mapped_column(String(40))
    descripcion: Mapped[str | None] = mapped_column(String(300))
    datos_antes: Mapped[dict | None] = mapped_column(JSONB)
    datos_despues: Mapped[dict | None] = mapped_column(JSONB)
