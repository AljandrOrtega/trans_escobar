"""UC-15 Procesar planilla de sueldos y viáticos de conductores."""
from datetime import date
from decimal import Decimal

from sqlalchemy import extract, func, or_, select
from sqlalchemy.orm import selectinload

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.timeutils import ahora
from app.models import Conductor, Liquidacion, PlanillaDetalle, PlanillaSueldos, Viaje
from app.models.enums import (
    AccionAuditoria,
    EstadoConductor,
    EstadoLiquidacion,
    EstadoPlanilla,
    EstadoViaje,
    RegularizacionSaldo,
)
from app.schemas.planilla import AjusteDetalleIn
from app.services import periodo_service
from app.services.auditoria_service import auditar

MOD = "planillas"
CERO = Decimal("0")


def _obtener(ctx, planilla_id: int, for_update: bool = False) -> PlanillaSueldos:
    stmt = select(PlanillaSueldos).options(selectinload(PlanillaSueldos.detalles).joinedload(PlanillaDetalle.conductor)
                                           ).where(PlanillaSueldos.id == planilla_id)
    if for_update:
        stmt = stmt.with_for_update(of=PlanillaSueldos)
    p = ctx.db.execute(stmt).unique().scalar_one_or_none()
    if p is None:
        raise NotFoundError("Planilla no encontrada")
    return p


def pendientes_de_liquidar(ctx, anio: int, mes: int) -> int:
    return ctx.db.execute(select(func.count(Viaje.id)).where(
        Viaje.estado == EstadoViaje.COMPLETADO, extract("year", Viaje.fecha_cierre) == anio,
        extract("month", Viaje.fecha_cierre) == mes)).scalar_one()


def a_dict(ctx, p: PlanillaSueldos, con_detalle: bool = True) -> dict:
    d = {k: getattr(p, k) for k in ("id", "anio", "mes", "estado", "aprobado_en", "pagado_en")}
    d["total_liquido"] = sum((x.liquido_pagable for x in p.detalles), CERO)
    d["total_bruto"] = sum((x.total_ganado + max(x.ajuste_viaticos, CERO) for x in p.detalles), CERO)
    d["viajes_liquidados"] = sum(x.cantidad_viajes for x in p.detalles)
    d["choferes"] = len(p.detalles)
    d["pagos_aprobados"] = sum(1 for x in p.detalles if x.aprobado)
    d["viajes_pendientes_liquidar"] = pendientes_de_liquidar(ctx, p.anio, p.mes)
    if con_detalle:
        d["detalles"] = p.detalles
    return d


def generar(ctx, anio: int, mes: int) -> PlanillaSueldos:
    periodo_service.validar_periodo_abierto(ctx.db, date(anio, mes, 1))
    p = ctx.db.execute(select(PlanillaSueldos).where(PlanillaSueldos.anio == anio, PlanillaSueldos.mes == mes)
                       .with_for_update()).scalar_one_or_none()
    ajustes_previos: dict[int, PlanillaDetalle] = {}
    if p is None:
        p = PlanillaSueldos(anio=anio, mes=mes, estado=EstadoPlanilla.BORRADOR, generado_por_id=ctx.usuario.id)
        ctx.db.add(p)
        ctx.db.flush()
    elif p.estado != EstadoPlanilla.BORRADOR:
        raise BusinessRuleError("La planilla ya fue aprobada; no se puede regenerar")
    else:
        # Regenerar conserva bonificaciones/descuentos ingresados manualmente
        ajustes_previos = {d.conductor_id: d for d in p.detalles}
        p.detalles.clear()
        ctx.db.flush()

    # Liquidaciones cerradas del mes agrupadas por conductor
    filas = ctx.db.execute(
        select(Viaje.conductor_id, func.count(Liquidacion.id), func.coalesce(func.sum(Liquidacion.total_flete_neto), 0),
               func.coalesce(func.sum(Liquidacion.comision_conductor), 0),
               func.coalesce(func.sum(Liquidacion.saldo_conductor).filter(
                   Liquidacion.regularizacion_saldo == RegularizacionSaldo.PLANILLA), 0))
        .join(Viaje, Viaje.id == Liquidacion.viaje_id)
        .where(Liquidacion.estado == EstadoLiquidacion.CERRADA,
               extract("year", Liquidacion.fecha_liquidacion) == anio,
               extract("month", Liquidacion.fecha_liquidacion) == mes)
        .group_by(Viaje.conductor_id)).all()
    por_conductor = {r[0]: r[1:] for r in filas}

    conductores = ctx.db.execute(select(Conductor).where(or_(
        Conductor.estado != EstadoConductor.INACTIVO, Conductor.id.in_(por_conductor.keys())))
        .order_by(Conductor.nombre_completo)).scalars().all()
    for c in conductores:
        cant, neto, comision, saldo_planilla = por_conductor.get(c.id, (0, 0, 0, 0))
        previo = ajustes_previos.get(c.id)
        det = PlanillaDetalle(
            conductor_id=c.id, cantidad_viajes=cant, total_flete_neto=Decimal(neto), sueldo_base=c.sueldo_base,
            comisiones=Decimal(comision),
            # saldo > 0: el chofer debe devolver → se descuenta; saldo < 0: se le reembolsa → se suma
            ajuste_viaticos=-Decimal(saldo_planilla),
            bonificaciones=previo.bonificaciones if previo else CERO,
            descuentos=previo.descuentos if previo else CERO,
            observaciones=previo.observaciones if previo else None)
        det.recalcular()
        p.detalles.append(det)
    p.generado_por_id = ctx.usuario.id
    ctx.db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="planilla", entidad_id=p.id,
            descripcion=f"Generación de planilla {mes:02d}/{anio} ({len(p.detalles)} conductores)")
    return _obtener(ctx, p.id)


def ajustar_detalle(ctx, planilla_id: int, detalle_id: int, data: AjusteDetalleIn) -> PlanillaSueldos:
    p = _obtener(ctx, planilla_id, for_update=True)
    if p.estado != EstadoPlanilla.BORRADOR:
        raise BusinessRuleError("Solo se pueden ajustar planillas en borrador")
    periodo_service.validar_periodo_abierto(ctx.db, date(p.anio, p.mes, 1))
    det = next((d for d in p.detalles if d.id == detalle_id), None)
    if det is None:
        raise NotFoundError("Detalle de planilla no encontrado")
    antes = {"bonificaciones": float(det.bonificaciones), "descuentos": float(det.descuentos)}
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(det, k, v)
    det.recalcular()
    if det.liquido_pagable < 0:
        raise BusinessRuleError("El líquido pagable no puede ser negativo")
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="planilla_detalle", entidad_id=det.id, antes=antes,
            despues={"bonificaciones": float(det.bonificaciones), "descuentos": float(det.descuentos)},
            descripcion=data.observaciones)
    return p


def aprobar_detalle(ctx, planilla_id: int, detalle_id: int, aprobado: bool) -> PlanillaSueldos:
    """Aprueba (o revierte) el pago de un chofer; al aprobar el último, la planilla queda 'Pendiente de pago'."""
    p = _obtener(ctx, planilla_id, for_update=True)
    if p.estado != EstadoPlanilla.BORRADOR:
        raise BusinessRuleError("La planilla ya fue aprobada")
    periodo_service.validar_periodo_abierto(ctx.db, date(p.anio, p.mes, 1))
    det = next((d for d in p.detalles if d.id == detalle_id), None)
    if det is None:
        raise NotFoundError("Detalle de planilla no encontrado")
    if aprobado and det.liquido_pagable < 0:
        raise BusinessRuleError("El líquido pagable no puede ser negativo")
    det.aprobado = aprobado
    auditar(ctx, MOD, AccionAuditoria.APROBAR if aprobado else AccionAuditoria.MODIFICAR,
            entidad="planilla_detalle", entidad_id=det.id,
            descripcion=f"{'Aprobación' if aprobado else 'Reversión'} del pago de {det.conductor_nombre} "
                        f"({p.mes:02d}/{p.anio})")
    if p.detalles and all(d.aprobado for d in p.detalles):
        return aprobar(ctx, p.id)
    return p


def aprobar(ctx, planilla_id: int) -> PlanillaSueldos:
    """El Contador aprueba el cálculo → 'Pendiente de pago'."""
    p = _obtener(ctx, planilla_id, for_update=True)
    if p.estado != EstadoPlanilla.BORRADOR:
        raise BusinessRuleError("La planilla no está en borrador")
    periodo_service.validar_periodo_abierto(ctx.db, date(p.anio, p.mes, 1))
    if any(d.liquido_pagable < 0 for d in p.detalles):
        raise BusinessRuleError("Hay conductores con líquido pagable negativo; revise los ajustes")
    p.estado = EstadoPlanilla.PENDIENTE_PAGO
    for d in p.detalles:
        d.aprobado = True
    p.aprobado_por_id = ctx.usuario.id
    p.aprobado_en = ahora()
    auditar(ctx, MOD, AccionAuditoria.APROBAR, entidad="planilla", entidad_id=p.id,
            descripcion=f"Aprobación de planilla {p.mes:02d}/{p.anio}")
    return p


def registrar_pago(ctx, planilla_id: int) -> PlanillaSueldos:
    """El Gerente aprueba y registra el pago."""
    p = _obtener(ctx, planilla_id, for_update=True)
    if p.estado != EstadoPlanilla.PENDIENTE_PAGO:
        raise BusinessRuleError("La planilla debe estar 'Pendiente de pago'")
    p.estado = EstadoPlanilla.PAGADA
    p.pagado_por_id = ctx.usuario.id
    p.pagado_en = ahora()
    auditar(ctx, MOD, AccionAuditoria.APROBAR, entidad="planilla", entidad_id=p.id,
            descripcion=f"Pago de planilla {p.mes:02d}/{p.anio}")
    return p


def listar(ctx, anio: int | None) -> list[PlanillaSueldos]:
    stmt = select(PlanillaSueldos).options(selectinload(PlanillaSueldos.detalles)).order_by(
        PlanillaSueldos.anio.desc(), PlanillaSueldos.mes.desc())
    if anio:
        stmt = stmt.where(PlanillaSueldos.anio == anio)
    return list(ctx.db.execute(stmt).scalars())


def obtener(ctx, planilla_id: int) -> PlanillaSueldos:
    return _obtener(ctx, planilla_id)
