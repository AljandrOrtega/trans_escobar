from datetime import date

from pydantic import BaseModel

from app.schemas.common import Money
from app.schemas.mantenimiento import AlertaMantenimientoOut


class RentabilidadViaje(BaseModel):
    viaje_id: int
    codigo: str | None
    fecha_liquidacion: date
    cliente: str
    placa: str
    conductor: str
    toneladas: Money
    distancia_km: int | None
    ingreso: Money
    gastos: Money
    comision: Money
    utilidad: Money
    margen_porcentaje: Money


class RentabilidadCliente(BaseModel):
    cliente: str
    viajes: int
    toneladas: Money
    ingreso: Money
    gastos: Money
    comision: Money
    utilidad: Money
    margen_porcentaje: Money


class RentabilidadUnidad(BaseModel):
    vehiculo_id: int
    placa: str
    viajes: int
    km_recorridos: int
    ingreso: Money
    gastos_viajes: Money
    comisiones: Money
    gastos_unidad: Money
    mantenimiento: Money
    utilidad: Money
    margen_porcentaje: Money


class Consolidado(BaseModel):
    desde: date
    hasta: date
    viajes_liquidados: int
    ingresos: Money
    gastos_ruta: Money
    mantenimiento: Money
    costo_personal: Money
    egresos: Money
    utilidad_neta: Money
    margen_porcentaje: Money


class SerieMes(BaseModel):
    mes: str
    ingresos: Money
    egresos: Money
    utilidad: Money


class DashboardFinanciero(BaseModel):
    kpis: Consolidado
    serie_mensual: list[SerieMes]
    facturado: Money
    meta_facturacion: Money
    cumplimiento_meta_porcentaje: Money | None
    cuentas_por_cobrar: Money
    viajes_margen_bajo: int
    top_clientes: list[RentabilidadCliente]


class DashboardOperativo(BaseModel):
    flota_por_estado: dict[str, int]
    viajes_activos_por_estado: dict[str, int]
    viajes_pendientes_liquidar: int
    alertas: dict[str, int]


class CuentaPorCobrar(BaseModel):
    cliente_id: int
    razon_social: str
    nit: str
    facturas: int
    total: Money
    d0_30: Money
    d31_60: Money
    d61_90: Money
    d90_mas: Money


class LibroVentasFila(BaseModel):
    fecha_emision: date
    numero_factura: str
    nit: str
    razon_social: str
    viaje: str | None
    concepto: str
    monto: Money
    pagado: Money
    saldo: Money
    estado: str


class CombustibleUnidad(BaseModel):
    vehiculo_id: int
    placa: str
    gasto_combustible: Money
    litros: Money
    km_recorridos: Money
    costo_por_km: Money | None
    km_por_litro: Money | None


class CostoCategoria(BaseModel):
    categoria: str
    monto: Money
    porcentaje: Money


class KmMensual(BaseModel):
    placa: str
    mes: str
    km: int
    viajes: int


class CostoMantenimientoUnidad(BaseModel):
    vehiculo_id: int
    placa: str
    tipo_vehiculo: str
    cantidad_ordenes: int
    costo_repuestos: Money
    costo_mano_obra: Money
    costo_preventivo: Money
    costo_correctivo: Money
    costo_total: Money


class CostoProveedor(BaseModel):
    taller_proveedor: str
    cantidad_ordenes: int
    costo_total: Money


class AlertaLicencia(BaseModel):
    conductor_id: int
    conductor: str
    vencimiento: date
    dias: int
    nivel: str


class AlertaDocumento(BaseModel):
    vehiculo_id: int
    placa: str
    documento: str
    vencimiento: date
    dias: int
    nivel: str


class AlertaMargen(BaseModel):
    liquidacion_id: int
    viaje_id: int
    codigo: str | None
    margen_porcentaje: Money
    margen_minimo: Money


class Alertas(BaseModel):
    mantenimiento: list[AlertaMantenimientoOut]
    licencias: list[AlertaLicencia]
    documentos_vehiculo: list[AlertaDocumento]
    margen_bajo: list[AlertaMargen] | None = None  # solo Gerencia
