import { http } from "../client";
import type {
  Alertas, CombustibleUnidad, Consolidado, CostoCategoria, CuentaPorCobrar, DashboardFinanciero, DashboardOperativo,
  FormatoExport, KmMensual, LibroVentasFila, RentabilidadCliente, RentabilidadUnidad, RentabilidadViaje,
} from "../types";

export interface Rango {
  desde?: string; // "YYYY-MM-DD"; por defecto, el mes en curso
  hasta?: string;
}

export interface FiltrosRentabilidad extends Rango {
  cliente_id?: number;
  vehiculo_id?: number;
}

export const reportesApi = {
  dashboardFinanciero: (r: Rango = {}) => http.get<DashboardFinanciero>("/reportes/dashboard/financiero", { ...r }),
  dashboardOperativo: () => http.get<DashboardOperativo>("/reportes/dashboard/operativo"),
  alertas: () => http.get<Alertas>("/reportes/alertas"),
  consolidado: (r: FiltrosRentabilidad = {}) => http.get<Consolidado>("/reportes/rentabilidad/consolidado", { ...r }),
  /** UC-22 "Exportar Reporte PDF" */
  ejecutivoPdf: (r: FiltrosRentabilidad = {}) => http.download("/reportes/rentabilidad/ejecutivo.pdf", { ...r }),
  rentabilidadViajes: (r: Rango & { cliente_id?: number; vehiculo_id?: number } = {}) =>
    http.get<RentabilidadViaje[]>("/reportes/rentabilidad/viajes", { ...r }),
  rentabilidadClientes: (r: Rango = {}) => http.get<RentabilidadCliente[]>("/reportes/rentabilidad/clientes", { ...r }),
  rentabilidadUnidades: (r: FiltrosRentabilidad = {}) => http.get<RentabilidadUnidad[]>("/reportes/rentabilidad/unidades", { ...r }),
  combustible: (r: Rango = {}) => http.get<CombustibleUnidad[]>("/reportes/combustible", { ...r }),
  kmMensual: (r: Rango = {}) => http.get<KmMensual[]>("/reportes/km-mensual", { ...r }),
  cuentasPorCobrar: (cliente_id?: number) => http.get<CuentaPorCobrar[]>("/reportes/cuentas-por-cobrar", { cliente_id }),
  libroVentas: (r: Rango = {}) => http.get<LibroVentasFila[]>("/reportes/libro-ventas", { ...r }),
  estructuraCostos: (r: Rango = {}) => http.get<CostoCategoria[]>("/reportes/estructura-costos", { ...r }),
  /** Descarga cualquiera de los reportes tabulares en Excel o PDF */
  exportar: (
    reporte: "rentabilidad/viajes" | "rentabilidad/clientes" | "rentabilidad/unidades" | "combustible" |
      "cuentas-por-cobrar" | "libro-ventas",
    formato: FormatoExport,
    r: Rango = {},
  ) => http.download(`/reportes/${reporte}`, { ...r, formato }),
};
