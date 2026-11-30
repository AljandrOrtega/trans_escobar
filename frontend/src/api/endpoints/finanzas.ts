import { http } from "../client";
import type {
  AjusteDetalle, Factura, FacturaCreate, FacturaDetalle, FormatoExport, Gasto, GastoCreate, GastoUpdate, Liquidacion,
  LiquidacionCreate, LiquidacionIn, Page, PagoIn, Planilla, PlanillaCompleta, QueryDe, ResumenGastos, Viaje,
} from "../types";

export type FiltrosGastos = QueryDe<"/api/gastos">;
export type FiltrosLiquidaciones = QueryDe<"/api/liquidaciones">;
export type FiltrosFacturas = QueryDe<"/api/facturas">;

export const gastosApi = {
  listar: (f: FiltrosGastos = {}) => http.get<Page<Gasto>>("/gastos", f),
  resumen: (f: QueryDe<"/api/gastos/resumen"> = {}) => http.get<ResumenGastos>("/gastos/resumen", f),
  exportar: (formato: FormatoExport, f: Omit<QueryDe<"/api/gastos/exportar">, "formato"> = {}) =>
    http.download("/gastos/exportar", { ...f, formato }),
  crear: (data: GastoCreate) => http.post<Gasto>("/gastos", data),
  actualizar: (id: number, data: GastoUpdate) => http.patch<Gasto>(`/gastos/${id}`, data),
  eliminar: (id: number) => http.del(`/gastos/${id}`),
};

export const liquidacionesApi = {
  /** UC-12/UC-26: calcula la hoja sin guardarla (para mostrar mientras el contador edita) */
  preview: (data: LiquidacionCreate) => http.post<Liquidacion>("/liquidaciones/preview", data),
  listar: (f: FiltrosLiquidaciones = {}) => http.get<Page<Liquidacion>>("/liquidaciones", f),
  crear: (data: LiquidacionCreate) => http.post<Liquidacion>("/liquidaciones", data),
  obtener: (id: number) => http.get<Liquidacion>(`/liquidaciones/${id}`),
  porViaje: (viajeId: number) => http.get<Liquidacion>(`/liquidaciones/por-viaje/${viajeId}`),
  actualizar: (id: number, data: LiquidacionIn) => http.put<Liquidacion>(`/liquidaciones/${id}`, data),
  cerrar: (id: number) => http.post<Liquidacion>(`/liquidaciones/${id}/cerrar`),
  reabrir: (id: number, motivo: string) => http.post<Liquidacion>(`/liquidaciones/${id}/reabrir`, { motivo }),
  descargarPdf: (id: number) => http.download(`/liquidaciones/${id}/pdf`),
};

export const facturasApi = {
  pendientes: (cliente_id?: number, page = 1, page_size = 25) =>
    http.get<Page<Viaje>>("/facturas/pendientes", { cliente_id, page, page_size }),
  listar: (f: FiltrosFacturas = {}) => http.get<Page<Factura>>("/facturas", f),
  crear: (data: FacturaCreate) => http.post<FacturaDetalle>("/facturas", data),
  obtener: (id: number) => http.get<FacturaDetalle>(`/facturas/${id}`),
  registrarPago: (id: number, data: PagoIn) => http.post<FacturaDetalle>(`/facturas/${id}/pagos`, data),
  anular: (id: number, motivo: string) => http.post<Factura>(`/facturas/${id}/anular`, { motivo }),
};

export const planillasApi = {
  listar: (anio?: number) => http.get<Planilla[]>("/planillas", { anio }),
  generar: (anio: number, mes: number) => http.post<PlanillaCompleta>("/planillas/generar", { anio, mes }),
  obtener: (id: number) => http.get<PlanillaCompleta>(`/planillas/${id}`),
  ajustar: (id: number, detalleId: number, data: AjusteDetalle) =>
    http.patch<PlanillaCompleta>(`/planillas/${id}/detalles/${detalleId}`, data),
  aprobar: (id: number) => http.post<PlanillaCompleta>(`/planillas/${id}/aprobar`),
  /** Aprobación del pago de un chofer; con todos aprobados, la planilla queda "Pendiente de pago" */
  aprobarDetalle: (id: number, detalleId: number, aprobado = true) =>
    http.post<PlanillaCompleta>(`/planillas/${id}/detalles/${detalleId}/aprobar`, { aprobado }),
  pagar: (id: number) => http.post<PlanillaCompleta>(`/planillas/${id}/pagar`),
  exportar: (id: number, formato: FormatoExport) => http.download(`/planillas/${id}/exportar`, { formato }),
  imprimir: (id: number) => http.imprimir(`/planillas/${id}/exportar`, { formato: "pdf" }),
};
