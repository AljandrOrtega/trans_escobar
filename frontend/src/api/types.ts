/**
 * Tipos de datos de la API. Se derivan de schema.d.ts, que se genera automáticamente desde FastAPI:
 *    npm run gen:api      (con el backend corriendo)
 * Así, si cambia un esquema en Python, TypeScript marca los errores en el frontend.
 */
import type { components, paths } from "./schema";

type S = components["schemas"];

/** Parámetros de búsqueda (query) de un endpoint GET, tal como los define FastAPI. */
export type QueryDe<P extends keyof paths> = paths[P] extends { get: { parameters: { query?: infer Q } } }
  ? NonNullable<Q>
  : never;

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

// ---- Enums ----
export type Rol = S["Rol"];
export type TipoVehiculo = S["TipoVehiculo"];
export type EstadoVehiculo = S["EstadoVehiculo"];
export type TipoComponente = S["TipoComponente"];
export type EstadoConductor = S["EstadoConductor"];
export type EstadoViaje = S["EstadoViaje"];
export type ConceptoFondo = S["ConceptoFondo"];
export type FormaEntrega = S["FormaEntrega"];
export type TipoLectura = S["TipoLectura"];
export type CategoriaGasto = S["CategoriaGasto"];
export type Moneda = S["Moneda"];
export type EstadoLiquidacion = S["EstadoLiquidacion"];
export type RegularizacionSaldo = S["RegularizacionSaldo"];
export type EstadoFactura = S["EstadoFactura"];
export type FormaPago = S["FormaPago"];
export type EstadoPlanilla = S["EstadoPlanilla"];
export type TipoMantenimiento = S["TipoMantenimiento"];
export type EstadoOrdenTrabajo = S["EstadoOrdenTrabajo"];
export type AccionComponente = S["AccionComponente"];
export type AccionAuditoria = S["AccionAuditoria"];

// ---- Autenticación y usuarios ----
export type LoginIn = S["LoginIn"];
export type TokenOut = S["TokenOut"];
export type Me = S["MeOut"];
export type UsuarioSesion = S["UsuarioSesion"];
export type Usuario = S["UsuarioOut"];
export type UsuarioCreate = S["UsuarioCreate"];
export type UsuarioUpdate = S["UsuarioUpdate"];
export type RolPermisos = S["RolOut"];

// ---- Flota ----
export type Vehiculo = S["VehiculoOut"];
export type ResumenFlota = S["ResumenFlotaOut"];
export type VehiculoDetalle = S["VehiculoDetalleOut"];
export type VehiculoCreate = S["VehiculoCreate"];
export type VehiculoUpdate = S["VehiculoUpdate"];
export type Componente = S["ComponenteOut"];
export type ComponenteIn = S["ComponenteIn"];
export type ComponenteUpdate = S["ComponenteUpdate"];
export type CambioEstadoVehiculo = S["CambioEstadoVehiculoIn"];
export type LecturaOdometro = S["LecturaOdometroOut"];

// ---- Conductores ----
export type Conductor = S["ConductorOut"];
export type ConductorCreate = S["ConductorCreate"];
export type ConductorUpdate = S["ConductorUpdate"];
export type ResumenConductores = S["ResumenConductoresOut"];

// ---- Comercial ----
export type Cliente = S["ClienteOut"];
export type ClienteCreate = S["ClienteCreate"];
export type ClienteUpdate = S["ClienteUpdate"];
export type ClienteListado = S["ClienteListadoOut"];
export type ClienteAltaComercial = S["ClienteAltaComercialIn"];
export type ResumenClientes = S["ResumenClientesOut"];
export type Producto = S["ProductoOut"];
export type ProductoIn = S["ProductoIn"];
export type Ruta = S["RutaOut"];
export type RutaIn = S["RutaIn"];
export type Tarifa = S["TarifaOut"];
export type TarifaCreate = S["TarifaCreate"];
export type TarifaAjuste = S["TarifaAjusteIn"];
export type TipoCambio = S["TipoCambioOut"];
export type TipoCambioIn = S["TipoCambioIn"];

// ---- Viajes ----
export type Viaje = S["ViajeListOut"];
export type ViajesPage = S["ViajesPageOut"];
export type ViajeDetalle = S["ViajeDetalleOut"];
export type ViajeCreate = S["ViajeCreate"];
export type ViajeUpdate = S["ViajeUpdate"];
export type Fondo = S["FondoOut"];
export type FondoIn = S["FondoIn"];
export type LecturaIn = S["LecturaOdometroIn"];
export type Incidencia = S["IncidenciaOut"];
export type IncidenciaIn = S["IncidenciaIn"];
export type Boleta = S["BoletaOut"];
export type BoletaIn = S["BoletaIn"];
export type LecturaResultado = S["LecturaResultadoOut"];
export type PerfilChofer = S["PerfilChoferOut"];

// ---- Finanzas ----
export type Gasto = S["GastoOut"];
export type GastoCreate = S["GastoCreate"];
export type GastoUpdate = S["GastoUpdate"];
export type ResumenGastos = S["ResumenGastosOut"];
export type Liquidacion = S["LiquidacionOut"];
export type LiquidacionIn = S["LiquidacionIn"];
export type LiquidacionCreate = S["LiquidacionCreate"];
export type Factura = S["FacturaOut"];
export type FacturaDetalle = S["FacturaDetalleOut"];
export type FacturaCreate = S["FacturaCreate"];
export type Pago = S["PagoOut"];
export type PagoIn = S["PagoIn"];
export type Planilla = S["PlanillaOut"];
export type PlanillaCompleta = S["PlanillaDetalleCompletaOut"];
export type PlanillaDetalle = S["PlanillaDetalleOut"];
export type AjusteDetalle = S["AjusteDetalleIn"];

// ---- Mantenimiento ----
export type OrdenTrabajo = S["OrdenTrabajoOut"];
export type OrdenTrabajoCreate = S["OrdenTrabajoCreate"];
export type CierreOrden = S["CierreOrdenIn"];
export type AlertaMantenimiento = S["AlertaMantenimientoOut"];
export type ResumenAlertas = S["ResumenAlertasOut"];
export type CostoMantenimientoUnidad = S["CostoMantenimientoUnidad"];
export type CostoProveedor = S["CostoProveedor"];

// ---- Reportes ----
export type DashboardFinanciero = S["DashboardFinanciero"];
export type DashboardOperativo = S["DashboardOperativo"];
export type Consolidado = S["Consolidado"];
export type RentabilidadViaje = S["RentabilidadViaje"];
export type RentabilidadCliente = S["RentabilidadCliente"];
export type RentabilidadUnidad = S["RentabilidadUnidad"];
export type CuentaPorCobrar = S["CuentaPorCobrar"];
export type LibroVentasFila = S["LibroVentasFila"];
export type CombustibleUnidad = S["CombustibleUnidad"];
export type CostoCategoria = S["CostoCategoria"];
export type KmMensual = S["KmMensual"];
export type Alertas = S["Alertas"];

// ---- Administración ----
export type Periodo = S["PeriodoOut"];
export type ValidarFecha = S["ValidarFechaOut"];
export type Parametro = S["ParametroOut"];
export type Auditoria = S["AuditoriaOut"];

export type FormatoExport = "xlsx" | "pdf";
