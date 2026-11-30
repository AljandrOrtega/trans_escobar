"""UC-08 Validar rango de fecha de registro + cierre de periodos (RN-05)."""
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.core.permissions import P_FECHA_SIN_LIMITE
from app.core.timeutils import ahora, hoy
from app.models import PeriodoContable
from app.models.enums import AccionAuditoria, EstadoPeriodo
from app.services import parametro_service
from app.services.auditoria_service import auditar

def mensaje_rn05(limite: int, detalle: str) -> str:
    """Mensaje del flujo de excepción E1 de UC-08, con el motivo concreto entre paréntesis."""
    return (f"No se puede registrar documentos en meses contables cerrados o con más de {limite} días de "
            f"antigüedad ({detalle})")


def periodo_cerrado(db: Session, fecha: date) -> bool:
    # Caché por petición: guardar una boleta valida el mismo mes para la boleta y para su liquidación
    cache: dict[tuple[int, int], bool] = db.info.setdefault("periodos_cerrados", {})
    clave = (fecha.year, fecha.month)
    if clave not in cache:
        p = db.execute(select(PeriodoContable).where(
            PeriodoContable.anio == fecha.year, PeriodoContable.mes == fecha.month)).scalar_one_or_none()
        cache[clave] = p is not None and p.estado == EstadoPeriodo.CERRADO
    return cache[clave]


def verificar_fecha(ctx, fecha: date, *, controlar_antiguedad: bool = True) -> str | None:
    """Devuelve None si la fecha es válida, o el motivo del rechazo."""
    if fecha > hoy():
        return "La fecha no puede ser posterior a la fecha actual"
    limite = parametro_service.obtener_int(ctx.db, "DIAS_MAX_ANTIGUEDAD_REGISTRO")
    if periodo_cerrado(ctx.db, fecha):
        return mensaje_rn05(limite, f"el periodo {fecha.month:02d}/{fecha.year} está cerrado")
    if controlar_antiguedad and not ctx.puede(P_FECHA_SIN_LIMITE) and fecha < hoy() - timedelta(days=limite):
        return mensaje_rn05(limite, f"el documento tiene {(hoy() - fecha).days} días; requiere autorización de Gerencia")
    return None


def validar_fecha(ctx, fecha: date, *, controlar_antiguedad: bool = True) -> None:
    motivo = verificar_fecha(ctx, fecha, controlar_antiguedad=controlar_antiguedad)
    if motivo:
        raise BusinessRuleError(motivo, code="RN-05")


def validar_periodo_abierto(db: Session, fecha: date) -> None:
    """Solo controla el cierre contable (para ediciones de documentos existentes)."""
    if periodo_cerrado(db, fecha):
        raise BusinessRuleError(f"El periodo {fecha.month:02d}/{fecha.year} está cerrado contablemente y es "
                                "inalterable sin autorización de Gerencia", code="RN-05")


def listar(db: Session, anio: int | None = None) -> list[PeriodoContable]:
    stmt = select(PeriodoContable).order_by(PeriodoContable.anio.desc(), PeriodoContable.mes.desc())
    if anio:
        stmt = stmt.where(PeriodoContable.anio == anio)
    return list(db.execute(stmt).scalars())


def _obtener_o_crear(db: Session, anio: int, mes: int) -> PeriodoContable:
    p = db.execute(select(PeriodoContable).where(PeriodoContable.anio == anio, PeriodoContable.mes == mes)
                   .with_for_update()).scalar_one_or_none()
    if p is None:
        p = PeriodoContable(anio=anio, mes=mes, estado=EstadoPeriodo.ABIERTO)
        db.add(p)
        db.flush()
    return p


def cerrar(ctx, anio: int, mes: int) -> PeriodoContable:
    if not 1 <= mes <= 12:
        raise BusinessRuleError("Mes inválido")
    if (anio, mes) >= (hoy().year, hoy().month):
        raise BusinessRuleError("Solo se pueden cerrar meses ya concluidos")
    p = _obtener_o_crear(ctx.db, anio, mes)
    if p.estado == EstadoPeriodo.CERRADO:
        raise BusinessRuleError("El periodo ya está cerrado")
    p.estado = EstadoPeriodo.CERRADO
    ctx.db.info.pop("periodos_cerrados", None)
    p.cerrado_por_id = ctx.usuario.id
    p.cerrado_en = ahora()
    auditar(ctx, "periodos", AccionAuditoria.CERRAR, entidad="periodo", entidad_id=f"{anio}-{mes:02d}",
            descripcion=f"Cierre contable {mes:02d}/{anio}")
    return p


def reabrir(ctx, anio: int, mes: int, motivo: str) -> PeriodoContable:
    p = _obtener_o_crear(ctx.db, anio, mes)
    if p.estado == EstadoPeriodo.ABIERTO:
        raise BusinessRuleError("El periodo ya está abierto")
    p.estado = EstadoPeriodo.ABIERTO
    ctx.db.info.pop("periodos_cerrados", None)
    auditar(ctx, "periodos", AccionAuditoria.REABRIR, entidad="periodo", entidad_id=f"{anio}-{mes:02d}",
            descripcion=f"Reapertura {mes:02d}/{anio}: {motivo}")
    return p
