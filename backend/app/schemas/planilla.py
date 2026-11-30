from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import EstadoPlanilla
from app.schemas.common import Money, ORMModel


class GenerarPlanillaIn(BaseModel):
    anio: int = Field(ge=2000, le=2100)
    mes: int = Field(ge=1, le=12)


class AjusteDetalleIn(BaseModel):
    """UC-15 alt. A: bonificación o descuento justificado."""
    bonificaciones: Decimal | None = Field(default=None, ge=0)
    descuentos: Decimal | None = Field(default=None, ge=0)
    observaciones: str | None = Field(default=None, max_length=300)


class PlanillaDetalleOut(ORMModel):
    id: int
    conductor_id: int
    conductor_nombre: str
    conductor_ci: str
    cantidad_viajes: int
    total_flete_neto: Money
    sueldo_base: Money
    comisiones: Money
    bonificaciones: Money
    descuentos: Money
    ajuste_viaticos: Money
    total_ganado: Money
    liquido_pagable: Money
    observaciones: str | None
    conductor_categoria: str
    bonificaciones_total: Money
    descuentos_total: Money
    aprobado: bool


class AprobarDetalleIn(BaseModel):
    aprobado: bool = True


class PlanillaOut(ORMModel):
    id: int
    anio: int
    mes: int
    estado: EstadoPlanilla
    aprobado_en: datetime | None
    pagado_en: datetime | None
    total_liquido: Money = Decimal("0")
    total_bruto: Money = Decimal("0")
    viajes_liquidados: int = 0
    choferes: int = 0
    pagos_aprobados: int = 0
    viajes_pendientes_liquidar: int = 0  # viajes del mes aún sin liquidar (advertencia)


class PlanillaDetalleCompletaOut(PlanillaOut):
    detalles: list[PlanillaDetalleOut]
