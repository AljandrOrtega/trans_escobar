import { http } from "../client";
import type { Auditoria, Page, Parametro, Periodo, QueryDe, ValidarFecha } from "../types";

export type FiltrosAuditoria = QueryDe<"/api/auditoria">;

export const periodosApi = {
  listar: (anio?: number) => http.get<Periodo[]>("/periodos", { anio }),
  /** UC-08: úsalo al salir de un campo fecha para avisar antes de guardar */
  validarFecha: (fecha: string) => http.get<ValidarFecha>("/periodos/validar-fecha", { fecha }),
  cerrar: (anio: number, mes: number) => http.post<Periodo>(`/periodos/${anio}/${mes}/cerrar`),
  reabrir: (anio: number, mes: number, motivo: string) =>
    http.post<Periodo>(`/periodos/${anio}/${mes}/reabrir`, { motivo }),
};

export const parametrosApi = {
  listar: () => http.get<Parametro[]>("/parametros"),
  actualizar: (clave: string, valor: string) => http.put<Parametro>(`/parametros/${clave}`, { valor }),
};

export const auditoriaApi = {
  listar: (f: FiltrosAuditoria = {}) => http.get<Page<Auditoria>>("/auditoria", f),
  modulos: () => http.get<string[]>("/auditoria/modulos"),
};
