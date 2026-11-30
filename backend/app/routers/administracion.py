"""Periodos contables (RN-05), parámetros y bitácora de auditoría (UC-23)."""
from datetime import date, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select

from app.core.deps import Contexto, requiere
from app.core.permissions import (
    P_AUDITORIA,
    P_PARAMETROS,
    P_PERIODOS_CERRAR,
    P_PERIODOS_REABRIR,
    P_PERIODOS_VER,
)
from app.models import Auditoria, Usuario
from app.models.enums import AccionAuditoria
from app.repositories.base import ilike, paginate
from app.routers._utils import Paginacion, paginacion
from app.schemas.auditoria import AuditoriaOut
from app.schemas.common import Page
from app.schemas.finanzas import (
    ParametroIn,
    ParametroOut,
    PeriodoOut,
    ReabrirIn,
    ValidarFechaOut,
)
from app.services import parametro_service, periodo_service

router = APIRouter(tags=["Administración"])


# ---------- Periodos ----------
@router.get("/periodos", response_model=list[PeriodoOut])
def periodos(anio: int | None = None, ctx: Contexto = Depends(requiere(P_PERIODOS_VER))):
    return periodo_service.listar(ctx.db, anio)


@router.get("/periodos/validar-fecha", response_model=ValidarFechaOut, summary="UC-08 Validar fecha antes de guardar")
def validar_fecha(fecha: date, ctx: Contexto = Depends(requiere())):
    motivo = periodo_service.verificar_fecha(ctx, fecha)
    return {"fecha": fecha, "valida": motivo is None, "motivo": motivo}


@router.post("/periodos/{anio}/{mes}/cerrar", response_model=PeriodoOut, summary="Cierre contable del mes")
def cerrar_periodo(anio: int, mes: int, ctx: Contexto = Depends(requiere(P_PERIODOS_CERRAR))):
    return periodo_service.cerrar(ctx, anio, mes)


@router.post("/periodos/{anio}/{mes}/reabrir", response_model=PeriodoOut, summary="Solo Gerencia")
def reabrir_periodo(anio: int, mes: int, data: ReabrirIn, ctx: Contexto = Depends(requiere(P_PERIODOS_REABRIR))):
    return periodo_service.reabrir(ctx, anio, mes, data.motivo)


# ---------- Parámetros ----------
@router.get("/parametros", response_model=list[ParametroOut])
def parametros(ctx: Contexto = Depends(requiere())):
    return parametro_service.listar(ctx.db)


@router.put("/parametros/{clave}", response_model=ParametroOut)
def actualizar_parametro(clave: str, data: ParametroIn, ctx: Contexto = Depends(requiere(P_PARAMETROS))):
    return parametro_service.actualizar(ctx, clave, data.valor)


# ---------- Auditoría ----------
@router.get("/auditoria", response_model=Page[AuditoriaOut], summary="UC-23 Bitácora de auditoría")
def auditoria(usuario: str | None = None, usuario_id: int | None = None, accion: AccionAuditoria | None = None,
              modulo: str | None = None, desde: datetime | None = None, hasta: datetime | None = None,
              solo_seguridad: bool = False,
              categoria: str | None = Query(None, pattern="^(operaciones|seguridad)$",
                                            description="operaciones: todo menos accesos · seguridad: accesos"),
              pag: Paginacion = Depends(paginacion), ctx: Contexto = Depends(requiere(P_AUDITORIA))):
    accesos = (AccionAuditoria.LOGIN, AccionAuditoria.LOGIN_FALLIDO)
    stmt = (select(Auditoria, Usuario.nombre_completo).outerjoin(Usuario, Usuario.id == Auditoria.usuario_id)
            .order_by(Auditoria.fecha_hora.desc(), Auditoria.id.desc()))
    if usuario_id:
        stmt = stmt.where(Auditoria.usuario_id == usuario_id)
    if categoria == "operaciones":
        stmt = stmt.where(Auditoria.accion.not_in(accesos))
    elif categoria == "seguridad":
        stmt = stmt.where(Auditoria.accion.in_(accesos))
    if usuario:
        stmt = stmt.where(Auditoria.username.ilike(ilike(usuario)))
    if accion:
        stmt = stmt.where(Auditoria.accion == accion)
    if modulo:
        stmt = stmt.where(Auditoria.modulo == modulo)
    if desde:
        stmt = stmt.where(Auditoria.fecha_hora >= desde)
    if hasta:
        stmt = stmt.where(Auditoria.fecha_hora <= hasta)
    if solo_seguridad:  # alt. A: intentos de acceso fallidos o con cuentas desactivadas
        stmt = stmt.where(Auditoria.accion == AccionAuditoria.LOGIN_FALLIDO)
    page, size = max(pag.page, 1), min(max(pag.page_size, 1), 200)
    total = ctx.db.execute(select(func.count()).select_from(stmt.order_by(None).subquery())).scalar_one()
    items = []
    for a, nombre in ctx.db.execute(stmt.offset((page - 1) * size).limit(size)).all():
        d = AuditoriaOut.model_validate(a).model_dump()
        d["usuario_nombre"] = nombre
        items.append(d)
    return {"items": items, "total": total, "page": page, "page_size": size}


@router.get("/auditoria/modulos", response_model=list[str], summary="Módulos presentes en la bitácora")
def auditoria_modulos(ctx: Contexto = Depends(requiere(P_AUDITORIA))):
    return list(ctx.db.execute(select(Auditoria.modulo).distinct().order_by(Auditoria.modulo)).scalars())
