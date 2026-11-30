"""Parámetros configurables sin tocar código (RU-CON-11)."""
import time
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models import Parametro
from app.models.enums import AccionAuditoria
from app.services.auditoria_service import auditar

DEFAULTS: dict[str, tuple[str, str]] = {
    "MARGEN_MINIMO_PORCENTAJE": ("15", "Margen mínimo de utilidad por viaje; por debajo se alerta"),
    "DIAS_MAX_ANTIGUEDAD_REGISTRO": ("30", "Antigüedad máxima de boletas/documentos"),
    "DIAS_ALERTA_LICENCIA": ("15", "Días de anticipación para alertar vencimiento de licencias"),
    "DIAS_ALERTA_DOCUMENTOS_VEHICULO": ("15", "Días de anticipación para SOAT / inspección técnica"),
    "PORCENTAJE_ALERTA_MANTENIMIENTO": ("90", "% de uso del intervalo de km a partir del cual se avisa (PROXIMO)"),
    "META_FACTURACION_MENSUAL": ("0", "Meta de facturación mensual en Bs"),
    "MAX_KM_POR_LECTURA": ("5000", "Máximo de km que puede avanzar el odómetro en una lectura de viaje (evita errores de tipeo)"),
    "NOMBRE_EMPRESA": ("Trans. Escobar", "Nombre para membretes de PDF"),
    "NIT_EMPRESA": ("", "NIT de la empresa para membretes"),
}


# Caché en memoria del proceso: los parámetros casi nunca cambian y leerlos costaba una ida y vuelta a la base en
# muchas peticiones (y una por fila en algunos listados). Se renueva cada 60 s y al editar un parámetro.
_CACHE_TTL = 60.0
_cache: dict[str, tuple[str, float]] = {}


def obtener(db: Session, clave: str) -> str:
    guardado = _cache.get(clave)
    if guardado and guardado[1] > time.monotonic():
        return guardado[0]
    p = db.get(Parametro, clave)
    if p is not None:
        valor = p.valor
    elif clave in DEFAULTS:
        valor = DEFAULTS[clave][0]
    else:
        raise NotFoundError(f"Parámetro {clave} no existe")
    _cache[clave] = (valor, time.monotonic() + _CACHE_TTL)
    return valor


def obtener_decimal(db: Session, clave: str) -> Decimal:
    return Decimal(obtener(db, clave) or "0")


def obtener_int(db: Session, clave: str) -> int:
    return int(Decimal(obtener(db, clave) or "0"))


def listar(db: Session) -> list[Parametro]:
    existentes = {p.clave: p for p in db.execute(select(Parametro)).scalars()}
    for clave, (valor, desc) in DEFAULTS.items():
        if clave not in existentes:
            existentes[clave] = Parametro(clave=clave, valor=valor, descripcion=desc)
    return sorted(existentes.values(), key=lambda p: p.clave)


def actualizar(ctx, clave: str, valor: str) -> Parametro:
    if clave not in DEFAULTS:
        raise NotFoundError(f"Parámetro {clave} no existe")
    if clave not in ("NOMBRE_EMPRESA", "NIT_EMPRESA"):
        try:
            if Decimal(valor) < 0:
                raise ValueError
        except Exception:
            raise BusinessRuleError("El valor debe ser un número mayor o igual a cero") from None
    p = ctx.db.get(Parametro, clave)
    anterior = p.valor if p else DEFAULTS[clave][0]
    if p is None:
        p = Parametro(clave=clave, valor=valor, descripcion=DEFAULTS[clave][1])
        ctx.db.add(p)
    else:
        p.valor = valor
    _cache.pop(clave, None)  # el próximo uso lee el valor nuevo
    auditar(ctx, "parametros", AccionAuditoria.MODIFICAR, entidad="parametro", entidad_id=clave,
            antes={"valor": anterior}, despues={"valor": valor})
    return p
