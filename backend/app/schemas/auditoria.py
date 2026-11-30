from datetime import datetime

from app.models.enums import AccionAuditoria
from app.schemas.common import ORMModel


class AuditoriaOut(ORMModel):
    id: int
    fecha_hora: datetime
    usuario_id: int | None
    username: str | None
    usuario_nombre: str | None = None
    rol: str | None
    ip: str | None
    modulo: str
    accion: AccionAuditoria
    entidad: str | None
    entidad_id: str | None
    descripcion: str | None
    datos_antes: dict | None
    datos_despues: dict | None
