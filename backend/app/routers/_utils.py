from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from fastapi import Query
from fastapi.responses import Response

from app.services import export_service, parametro_service


@dataclass
class Paginacion:
    page: int
    page_size: int


def paginacion(page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=200)) -> Paginacion:
    return Paginacion(page, page_size)


class Formato(StrEnum):
    json = "json"
    xlsx = "xlsx"
    pdf = "pdf"


def archivo(contenido: bytes, nombre: str, media_type: str) -> Response:
    return Response(contenido, media_type=media_type,
                    headers={"Content-Disposition": f'attachment; filename="{nombre}"'})


def exportar(ctx, formato: Formato, titulo: str, columnas, filas: list[dict], nombre: str,
             desde: date | None = None, hasta: date | None = None):
    """Devuelve las filas como JSON, o como archivo Excel/PDF si se pide ?formato=xlsx|pdf (RNF-11)."""
    if formato == Formato.json:
        return filas
    sub = f"Periodo: {desde:%d/%m/%Y} al {hasta:%d/%m/%Y}" if desde and hasta else None
    if formato == Formato.xlsx:
        return archivo(export_service.excel(titulo, columnas, filas, sub), f"{nombre}.xlsx", export_service.XLSX)
    empresa = parametro_service.obtener(ctx.db, "NOMBRE_EMPRESA")
    nit = parametro_service.obtener(ctx.db, "NIT_EMPRESA")
    return archivo(export_service.pdf_tabla(empresa, nit, titulo, columnas, filas, sub), f"{nombre}.pdf",
                   export_service.PDF)
