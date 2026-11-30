"""Matriz de permisos por rol (RF-01, RF-02, RNF-04, RNF-05, RU-SIS-02).

El frontend recibe la lista de permisos en /auth/me para armar el menú;
el backend la vuelve a verificar en cada endpoint.
"""
from app.models.enums import Rol

P_USUARIOS = "usuarios:gestionar"
P_FLOTA_VER = "flota:ver"
P_FLOTA = "flota:gestionar"
P_CONDUCTORES_VER = "conductores:ver"
P_CONDUCTORES = "conductores:gestionar"
P_CLIENTES_VER = "clientes:ver"
P_CLIENTES = "clientes:gestionar"
P_CATALOGOS = "catalogos:gestionar"          # productos y rutas
P_TARIFAS_VER = "tarifas:ver"
P_TARIFAS = "tarifas:gestionar"
P_VIAJES_VER = "viajes:ver"
P_VIAJES = "viajes:programar"
P_ODOMETRO = "odometro:registrar"
P_BOLETAS = "boletas:registrar"
P_GASTOS_VER = "gastos:ver"
P_GASTOS = "gastos:gestionar"
P_LIQ_VER = "liquidaciones:ver"
P_LIQ = "liquidaciones:gestionar"
P_LIQ_REABRIR = "liquidaciones:reabrir"
P_FACTURAS_VER = "facturas:ver"
P_FACTURAS = "facturas:gestionar"
P_PLANILLAS_VER = "planillas:ver"
P_PLANILLAS = "planillas:gestionar"
P_PLANILLAS_PAGAR = "planillas:aprobar_pago"
P_MANT_VER = "mantenimiento:ver"
P_MANT = "mantenimiento:gestionar"
P_DIVISAS = "divisas:gestionar"
P_PERIODOS_VER = "periodos:ver"
P_PERIODOS_CERRAR = "periodos:cerrar"
P_PERIODOS_REABRIR = "periodos:reabrir"
P_PARAMETROS = "parametros:gestionar"
P_REP_OPERATIVOS = "reportes:operativos"
P_REP_CONTABLES = "reportes:contables"
P_REP_RENTABILIDAD = "reportes:rentabilidad"   # solo Gerente (RU-GER-07)
P_AUDITORIA = "auditoria:ver"
P_FECHA_SIN_LIMITE = "fechas:sin_limite_antiguedad"  # puede registrar documentos de más de 30 días
P_PORTAL_CHOFER = "portal_chofer"

TODOS = {v for k, v in dict(globals()).items() if k.startswith("P_")}

PERMISOS_POR_ROL: dict[Rol, set[str]] = {
    Rol.GERENTE: TODOS - {P_PORTAL_CHOFER},
    Rol.ADMINISTRADOR: {
        P_USUARIOS, P_FLOTA_VER, P_FLOTA, P_CONDUCTORES_VER, P_CONDUCTORES, P_CLIENTES_VER, P_CLIENTES,
        P_CATALOGOS, P_TARIFAS_VER, P_TARIFAS, P_VIAJES_VER, P_VIAJES, P_ODOMETRO, P_GASTOS_VER, P_GASTOS,
        P_MANT_VER, P_MANT, P_DIVISAS, P_PERIODOS_VER, P_REP_OPERATIVOS, P_AUDITORIA, P_BOLETAS,
    },
    Rol.CONTADOR: {
        P_FLOTA_VER, P_CONDUCTORES_VER, P_CLIENTES_VER, P_CLIENTES, P_CATALOGOS, P_TARIFAS_VER, P_TARIFAS,
        P_VIAJES_VER, P_BOLETAS, P_GASTOS_VER, P_GASTOS, P_LIQ_VER, P_LIQ, P_FACTURAS_VER, P_FACTURAS,
        P_PLANILLAS_VER, P_PLANILLAS, P_MANT_VER, P_DIVISAS, P_PERIODOS_VER, P_PERIODOS_CERRAR,
        P_REP_OPERATIVOS, P_REP_CONTABLES,
    },
    Rol.CHOFER: {P_PORTAL_CHOFER},
}


def permisos_de(rol: Rol | str) -> set[str]:
    return PERMISOS_POR_ROL.get(Rol(rol), set())


# Módulos funcionales que muestra la pantalla "Gestión de Usuarios, Roles y Permisos".
# Un rol "tiene" el módulo si posee alguno de los permisos clave.
MODULOS: list[tuple[str, set[str]]] = [
    ("Usuarios y roles", {P_USUARIOS}),
    ("Control de balanza", {P_VIAJES}),
    ("Liquidación financiera", {P_LIQ}),
    ("Reportes gerenciales", {P_REP_OPERATIVOS, P_REP_CONTABLES, P_REP_RENTABILIDAD}),
    ("Mantenimiento", {P_MANT, P_PORTAL_CHOFER}),
]


def modulos_de(rol: Rol | str) -> list[str]:
    permisos = permisos_de(rol)
    return [nombre for nombre, claves in MODULOS if claves & permisos]
