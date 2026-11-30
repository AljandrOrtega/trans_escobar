"""Registro de bitácora (RU-SIS-03). Se escribe en la misma transacción que la operación auditada."""
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.models import Auditoria, Usuario
from app.models.enums import AccionAuditoria


def snapshot(obj: Any) -> dict:
    """Copia serializable de las columnas de un modelo (para 'antes/después')."""
    if obj is None:
        return {}
    data = {}
    for col in inspect(obj).mapper.column_attrs:
        v = getattr(obj, col.key)
        if col.key in ("password_hash", "created_at", "updated_at"):
            continue
        if isinstance(v, Decimal):
            v = float(v)
        elif isinstance(v, (date, datetime)):
            v = v.isoformat()
        elif isinstance(v, Enum):
            v = v.value
        data[col.key] = v
    return data


def diff(antes: dict, despues: dict) -> tuple[dict, dict]:
    cambiados = {k for k in set(antes) | set(despues) if antes.get(k) != despues.get(k)}
    return {k: antes.get(k) for k in cambiados}, {k: despues.get(k) for k in cambiados}


def registrar(
    db: Session,
    usuario: Usuario | None,
    modulo: str,
    accion: AccionAuditoria,
    *,
    entidad: str | None = None,
    entidad_id: Any = None,
    descripcion: str | None = None,
    antes: dict | None = None,
    despues: dict | None = None,
    ip: str | None = None,
    username: str | None = None,
) -> None:
    if antes is not None and despues is not None:
        antes, despues = diff(antes, despues)
    db.add(Auditoria(
        usuario_id=usuario.id if usuario else None,
        username=usuario.username if usuario else username,
        rol=usuario.rol.value if usuario else None,
        ip=ip,
        modulo=modulo,
        accion=accion,
        entidad=entidad,
        entidad_id=str(entidad_id) if entidad_id is not None else None,
        descripcion=descripcion,
        datos_antes=antes or None,
        datos_despues=despues or None,
    ))


def auditar(ctx, modulo: str, accion: AccionAuditoria, **kw) -> None:
    registrar(ctx.db, ctx.usuario, modulo, accion, ip=ctx.ip, **kw)
