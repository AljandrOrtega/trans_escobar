"""Utilidades de acceso a datos compartidas por los servicios."""
from typing import Any, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError

M = TypeVar("M")


def get_or_404(db: Session, model: type[M], id_: Any, nombre: str = "Registro", *, for_update: bool = False) -> M:
    if for_update:
        obj = db.execute(select(model).where(model.id == id_).with_for_update()).scalar_one_or_none()  # type: ignore[attr-defined]
    else:
        obj = db.get(model, id_)
    if obj is None:
        raise NotFoundError(f"{nombre} no encontrado")
    return obj


def paginate(db: Session, stmt: Select, page: int, page_size: int) -> dict:
    """Ejecuta un SELECT paginado y devuelve {items, total, page, page_size}."""
    page = max(page, 1)
    page_size = min(max(page_size, 1), 200)
    offset = (page - 1) * page_size
    items = db.execute(stmt.offset(offset).limit(page_size)).scalars().unique().all()
    if 0 < len(items) < page_size or (page == 1 and not items):
        # Página incompleta: es la última, así que el total se deduce sin otra consulta (ahorra una ida y vuelta)
        total = offset + len(items)
    else:
        total = db.execute(select(func.count()).select_from(stmt.order_by(None).subquery())).scalar_one()
    return {"items": list(items), "total": total, "page": page, "page_size": page_size}


def ilike(texto: str) -> str:
    return f"%{texto.strip()}%"
