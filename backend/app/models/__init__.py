"""Importa todos los modelos para que Base.metadata los conozca."""
from app.models.auditoria import Auditoria
from app.models.base import Base
from app.models.comercial import Cliente, Producto, Ruta, Tarifa, TipoCambio
from app.models.conductor import Conductor
from app.models.finanzas import (
    Factura,
    Gasto,
    Liquidacion,
    PagoCliente,
    Parametro,
    PeriodoContable,
)
from app.models.flota import ComponenteVehiculo, Vehiculo
from app.models.mantenimiento import OrdenTrabajo, OrdenTrabajoComponente
from app.models.planilla import PlanillaDetalle, PlanillaSueldos
from app.models.usuario import Usuario
from app.models.viaje import (
    BoletaDescarga,
    FondoViaje,
    IncidenciaViaje,
    LecturaOdometro,
    Viaje,
)

__all__ = [
    "Auditoria", "Base", "BoletaDescarga", "Cliente", "ComponenteVehiculo", "Conductor", "Factura", "FondoViaje",
    "Gasto", "IncidenciaViaje", "LecturaOdometro", "Liquidacion", "OrdenTrabajo", "OrdenTrabajoComponente",
    "PagoCliente", "Parametro", "PeriodoContable", "PlanillaDetalle", "PlanillaSueldos", "Producto", "Ruta",
    "Tarifa", "TipoCambio", "Usuario", "Vehiculo", "Viaje",
]
