from decimal import Decimal

from fastapi import APIRouter, Depends

from app.core.deps import Contexto, requiere
from app.core.permissions import P_PLANILLAS, P_PLANILLAS_PAGAR, P_PLANILLAS_VER
from app.core.timeutils import hoy
from app.routers._utils import Formato, archivo, exportar
from app.schemas.planilla import (
    AjusteDetalleIn,
    AprobarDetalleIn,
    GenerarPlanillaIn,
    PlanillaDetalleCompletaOut,
    PlanillaOut,
)
from app.services import export_planilla, export_service, parametro_service, planilla_service

router = APIRouter(prefix="/planillas", tags=["Planilla de sueldos"])
ver, gestionar = requiere(P_PLANILLAS_VER), requiere(P_PLANILLAS)

COLUMNAS = [("conductor_nombre", "Conductor"), ("conductor_ci", "CI"), ("cantidad_viajes", "Viajes"),
            ("total_flete_neto", "Flete neto Bs"), ("sueldo_base", "Sueldo base"), ("comisiones", "Comisiones"),
            ("bonificaciones", "Bonificaciones"), ("descuentos", "Descuentos"), ("ajuste_viaticos", "Ajuste viáticos"),
            ("liquido_pagable", "Líquido pagable"), ("observaciones", "Observaciones")]


@router.get("", response_model=list[PlanillaOut])
def listar(anio: int | None = None, ctx: Contexto = Depends(ver)):
    return [planilla_service.a_dict(ctx, p, con_detalle=False) for p in planilla_service.listar(ctx, anio)]


@router.post("/generar", response_model=PlanillaDetalleCompletaOut, summary="UC-15 Generar planilla del periodo")
def generar(data: GenerarPlanillaIn, ctx: Contexto = Depends(gestionar)):
    return planilla_service.a_dict(ctx, planilla_service.generar(ctx, data.anio, data.mes))


@router.get("/{planilla_id}", response_model=PlanillaDetalleCompletaOut)
def obtener(planilla_id: int, ctx: Contexto = Depends(ver)):
    return planilla_service.a_dict(ctx, planilla_service.obtener(ctx, planilla_id))


@router.patch("/{planilla_id}/detalles/{detalle_id}", response_model=PlanillaDetalleCompletaOut,
              summary="UC-15 alt. A Bonificación o descuento")
def ajustar(planilla_id: int, detalle_id: int, data: AjusteDetalleIn, ctx: Contexto = Depends(gestionar)):
    return planilla_service.a_dict(ctx, planilla_service.ajustar_detalle(ctx, planilla_id, detalle_id, data))


@router.post("/{planilla_id}/detalles/{detalle_id}/aprobar", response_model=PlanillaDetalleCompletaOut,
             summary="Aprobar el pago de un chofer")
def aprobar_detalle(planilla_id: int, detalle_id: int, data: AprobarDetalleIn, ctx: Contexto = Depends(gestionar)):
    return planilla_service.a_dict(ctx, planilla_service.aprobar_detalle(ctx, planilla_id, detalle_id, data.aprobado))


@router.post("/{planilla_id}/aprobar", response_model=PlanillaDetalleCompletaOut, summary="Contador: pendiente de pago")
def aprobar(planilla_id: int, ctx: Contexto = Depends(gestionar)):
    return planilla_service.a_dict(ctx, planilla_service.aprobar(ctx, planilla_id))


@router.post("/{planilla_id}/pagar", response_model=PlanillaDetalleCompletaOut, summary="Gerente: aprobar pago")
def pagar(planilla_id: int, ctx: Contexto = Depends(requiere(P_PLANILLAS_PAGAR))):
    return planilla_service.a_dict(ctx, planilla_service.registrar_pago(ctx, planilla_id))


@router.get("/{planilla_id}/exportar", summary="UC-16 Planilla en PDF o Excel")
def exportar_planilla(planilla_id: int, formato: Formato = Formato.pdf, ctx: Contexto = Depends(ver)):
    p = planilla_service.obtener(ctx, planilla_id)
    if formato != Formato.json and p.estado.value == "BORRADOR":
        from app.core.exceptions import BusinessRuleError
        raise BusinessRuleError("No se puede exportar un borrador: apruebe todos los pagos de la planilla",
                                code="PLANILLA_BORRADOR")
    filas = [{c: getattr(d, c) for c, _ in COLUMNAS} for d in p.detalles]
    if formato == Formato.json:
        return exportar(ctx, formato, "", COLUMNAS, filas, "")
    # PDF y Excel con el diseño de la vista previa (logo, título centrado, datos, total y firmas)
    datos = export_planilla.DatosPlanilla(
        empresa=parametro_service.obtener(ctx.db, "NOMBRE_EMPRESA"), nit=parametro_service.obtener(ctx.db, "NIT_EMPRESA"),
        mes=p.mes, anio=p.anio, estado=p.estado.value, responsable=ctx.usuario.nombre_completo, emision=hoy(),
        filas=filas, total=sum((d.liquido_pagable for d in p.detalles), Decimal("0")))
    nombre = f"planilla_{p.anio}_{p.mes:02d}"
    if formato == Formato.xlsx:
        return archivo(export_planilla.excel(datos), f"{nombre}.xlsx", export_service.XLSX)
    return archivo(export_planilla.pdf(datos), f"{nombre}.pdf", export_service.PDF)
