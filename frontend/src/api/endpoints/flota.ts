import { http } from "../client";
import type {
  AlertaMantenimiento, CambioEstadoVehiculo, CierreOrden, ComponenteIn, ComponenteUpdate, CostoMantenimientoUnidad,
  CostoProveedor, FormatoExport, ResumenAlertas, LecturaOdometro, OrdenTrabajo, OrdenTrabajoCreate, Page, QueryDe, ResumenFlota, TipoComponente,
  Vehiculo, VehiculoCreate, VehiculoDetalle, VehiculoUpdate,
} from "../types";

export type FiltrosVehiculos = QueryDe<"/api/vehiculos">;
export type FiltrosOrdenes = QueryDe<"/api/mantenimiento/ordenes">;
export type FiltrosCostos = QueryDe<"/api/mantenimiento/costos">;

export const vehiculosApi = {
  listar: (f: FiltrosVehiculos = {}) => http.get<Page<Vehiculo>>("/vehiculos", f),
  resumen: () => http.get<ResumenFlota>("/vehiculos/resumen"),
  obtener: (id: number) => http.get<VehiculoDetalle>(`/vehiculos/${id}`),
  crear: (data: VehiculoCreate) => http.post<VehiculoDetalle>("/vehiculos", data),
  actualizar: (id: number, data: VehiculoUpdate) => http.patch<VehiculoDetalle>(`/vehiculos/${id}`, data),
  cambiarEstado: (id: number, data: CambioEstadoVehiculo) => http.post<VehiculoDetalle>(`/vehiculos/${id}/estado`, data),
  agregarComponente: (id: number, data: ComponenteIn) =>
    http.post<VehiculoDetalle>(`/vehiculos/${id}/componentes`, data),
  actualizarComponente: (id: number, componenteId: number, data: ComponenteUpdate) =>
    http.patch<VehiculoDetalle>(`/vehiculos/${id}/componentes/${componenteId}`, data),
  lecturas: (id: number, page = 1, page_size = 25) =>
    http.get<Page<LecturaOdometro>>(`/vehiculos/${id}/lecturas`, { page, page_size }),
};

export const mantenimientoApi = {
  alertas: (tipo_componente?: TipoComponente, q?: string) =>
    http.get<AlertaMantenimiento[]>("/mantenimiento/alertas", { tipo_componente, q }),
  resumenAlertas: () => http.get<ResumenAlertas>("/mantenimiento/alertas/resumen"),
  listarOrdenes: (f: FiltrosOrdenes = {}) => http.get<Page<OrdenTrabajo>>("/mantenimiento/ordenes", f),
  obtenerOrden: (id: number) => http.get<OrdenTrabajo>(`/mantenimiento/ordenes/${id}`),
  crearOrden: (data: OrdenTrabajoCreate) => http.post<OrdenTrabajo>("/mantenimiento/ordenes", data),
  cerrarOrden: (id: number, data: CierreOrden) => http.post<OrdenTrabajo>(`/mantenimiento/ordenes/${id}/cerrar`, data),
  costos: (f: FiltrosCostos = {}) => http.get<CostoMantenimientoUnidad[]>("/mantenimiento/costos", f),
  costosProveedores: (desde?: string, hasta?: string) =>
    http.get<CostoProveedor[]>("/mantenimiento/costos/proveedores", { desde, hasta }),
  exportarCostos: (formato: FormatoExport, f: FiltrosCostos = {}) =>
    http.download("/mantenimiento/costos", { ...f, formato }),
};
