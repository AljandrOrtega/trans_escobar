"""Valores permitidos (se guardan como texto en la BD con restricción CHECK)."""
from enum import StrEnum


class Rol(StrEnum):
    GERENTE = "GERENTE"
    ADMINISTRADOR = "ADMINISTRADOR"
    CONTADOR = "CONTADOR"
    CHOFER = "CHOFER"


class TipoVehiculo(StrEnum):
    TRACTOCAMION = "TRACTOCAMION"
    SEMIRREMOLQUE = "SEMIRREMOLQUE"
    VOLQUETA = "VOLQUETA"


# Unidades motorizadas (tienen odómetro propio y conductor)
TIPOS_MOTORIZADOS = {TipoVehiculo.TRACTOCAMION, TipoVehiculo.VOLQUETA}


class EstadoVehiculo(StrEnum):
    DISPONIBLE = "DISPONIBLE"
    EN_VIAJE = "EN_VIAJE"
    EN_TALLER = "EN_TALLER"
    MANTENIMIENTO_PENDIENTE = "MANTENIMIENTO_PENDIENTE"  # RN-04: cumplió ciclo de km
    FUERA_DE_SERVICIO = "FUERA_DE_SERVICIO"


class TipoComponente(StrEnum):
    ACEITE_MOTOR = "ACEITE_MOTOR"
    FILTRO_ACEITE = "FILTRO_ACEITE"
    FILTRO_AIRE = "FILTRO_AIRE"
    FILTRO_COMBUSTIBLE = "FILTRO_COMBUSTIBLE"
    NEUMATICOS = "NEUMATICOS"
    FRENOS = "FRENOS"
    SISTEMA_HIDRAULICO = "SISTEMA_HIDRAULICO"
    OTRO = "OTRO"


class EstadoConductor(StrEnum):
    ACTIVO = "ACTIVO"
    DESCANSO = "DESCANSO"
    INACTIVO = "INACTIVO"


class EstadoViaje(StrEnum):
    PROGRAMADO = "PROGRAMADO"
    EN_TRANSITO = "EN_TRANSITO"
    CARGA_ENTREGADA = "CARGA_ENTREGADA"
    COMPLETADO = "COMPLETADO"  # boleta registrada, pendiente de liquidación
    LIQUIDADO = "LIQUIDADO"
    ANULADO = "ANULADO"


VIAJE_ACTIVO = {EstadoViaje.PROGRAMADO, EstadoViaje.EN_TRANSITO, EstadoViaje.CARGA_ENTREGADA}


class ConceptoFondo(StrEnum):
    VIATICOS = "VIATICOS"
    PEAJES = "PEAJES"
    COMBUSTIBLE = "COMBUSTIBLE"


class FormaEntrega(StrEnum):
    EFECTIVO = "EFECTIVO"
    TRANSFERENCIA = "TRANSFERENCIA"
    VALE = "VALE"


class TipoLectura(StrEnum):
    INICIO = "INICIO"
    FIN = "FIN"
    CONTROL = "CONTROL"
    TALLER = "TALLER"


class CategoriaGasto(StrEnum):
    COMBUSTIBLE = "COMBUSTIBLE"
    PEAJES = "PEAJES"
    VIATICOS_ADICIONALES = "VIATICOS_ADICIONALES"
    ALIMENTACION = "ALIMENTACION"
    EMERGENCIA_RUTA = "EMERGENCIA_RUTA"
    OTRO = "OTRO"


class Moneda(StrEnum):
    BOB = "BOB"
    USD = "USD"


class EstadoLiquidacion(StrEnum):
    BORRADOR = "BORRADOR"
    CERRADA = "CERRADA"


class RegularizacionSaldo(StrEnum):
    NINGUNA = "NINGUNA"      # saldo cero
    EFECTIVO = "EFECTIVO"    # se devolvió/reembolsó en el momento
    PLANILLA = "PLANILLA"    # se descuenta/abona en la planilla del mes


class EstadoFactura(StrEnum):
    PENDIENTE = "PENDIENTE"
    PARCIAL = "PARCIAL"
    CANCELADA = "CANCELADA"
    ANULADA = "ANULADA"


class FormaPago(StrEnum):
    EFECTIVO = "EFECTIVO"
    TRANSFERENCIA = "TRANSFERENCIA"
    CHEQUE = "CHEQUE"
    DEPOSITO = "DEPOSITO"


class EstadoPeriodo(StrEnum):
    ABIERTO = "ABIERTO"
    CERRADO = "CERRADO"


class EstadoPlanilla(StrEnum):
    BORRADOR = "BORRADOR"
    PENDIENTE_PAGO = "PENDIENTE_PAGO"
    PAGADA = "PAGADA"


class TipoMantenimiento(StrEnum):
    PREVENTIVO = "PREVENTIVO"
    CORRECTIVO = "CORRECTIVO"


class EstadoOrdenTrabajo(StrEnum):
    ABIERTA = "ABIERTA"
    CERRADA = "CERRADA"


class AccionComponente(StrEnum):
    SUSTITUCION = "SUSTITUCION"  # reinicia contador a 0 (UC-24)
    ROTACION = "ROTACION"        # conserva lectura acumulada (UC-24 alt. A)


class AccionAuditoria(StrEnum):
    LOGIN = "LOGIN"
    LOGIN_FALLIDO = "LOGIN_FALLIDO"
    CREAR = "CREAR"
    MODIFICAR = "MODIFICAR"
    ELIMINAR = "ELIMINAR"
    ANULAR = "ANULAR"
    CERRAR = "CERRAR"
    REABRIR = "REABRIR"
    APROBAR = "APROBAR"
