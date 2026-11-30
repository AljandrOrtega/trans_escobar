import { http } from "../client";
import type { Conductor, ConductorCreate, ConductorUpdate, Page, QueryDe, ResumenConductores, Viaje } from "../types";

export type FiltrosConductores = QueryDe<"/api/conductores">;

export const conductoresApi = {
  listar: (f: FiltrosConductores = {}) => http.get<Page<Conductor>>("/conductores", f),
  resumen: () => http.get<ResumenConductores>("/conductores/resumen"),
  obtener: (id: number) => http.get<Conductor>(`/conductores/${id}`),
  crear: (data: ConductorCreate) => http.post<Conductor>("/conductores", data),
  actualizar: (id: number, data: ConductorUpdate) => http.patch<Conductor>(`/conductores/${id}`, data),
  historial: (id: number, page = 1, page_size = 25) =>
    http.get<Page<Viaje>>(`/conductores/${id}/viajes`, { page, page_size }),
};
