import { http } from "../client";
import type {
  BoletaIn, Fondo, FondoIn, FormatoExport, Incidencia, IncidenciaIn, LecturaIn, LecturaOdometro, LecturaResultado,
  Page, PerfilChofer, QueryDe, Viaje, ViajeCreate, ViajeDetalle, ViajesPage, ViajeUpdate,
} from "../types";

export type FiltrosViajes = QueryDe<"/api/viajes">;
export type FiltrosExportViajes = Omit<QueryDe<"/api/viajes/exportar">, "formato">;

export const viajesApi = {
  /** UC-10 / UC-11: planilla general con búsqueda avanzada */
  listar: (f: FiltrosViajes = {}) => http.get<ViajesPage>("/viajes", f),
  exportar: (formato: FormatoExport, f: FiltrosExportViajes = {}) => http.download("/viajes/exportar", { ...f, formato }),
  enCurso: () => http.get<Record<string, Viaje[]>>("/viajes/en-curso"),
  obtener: (id: number) => http.get<ViajeDetalle>(`/viajes/${id}`),
  /** UC-06: programar viaje y asignar viáticos */
  crear: (data: ViajeCreate) => http.post<ViajeDetalle>("/viajes", data),
  actualizar: (id: number, data: ViajeUpdate) => http.patch<ViajeDetalle>(`/viajes/${id}`, data),
  anular: (id: number, motivo: string) => http.post<ViajeDetalle>(`/viajes/${id}/anular`, { motivo }),
  agregarFondo: (id: number, data: FondoIn) => http.post<Fondo>(`/viajes/${id}/fondos`, data),
  /** UC-17: lectura de odómetro (chofer o administrador) */
  registrarLectura: (id: number, data: LecturaIn) => http.post<LecturaResultado>(`/viajes/${id}/lecturas`, data),
  lecturas: (id: number) => http.get<LecturaOdometro[]>(`/viajes/${id}/lecturas`),
  marcarEntrega: (id: number) => http.post<ViajeDetalle>(`/viajes/${id}/entrega`),
  registrarIncidencia: (id: number, data: IncidenciaIn) => http.post<Incidencia>(`/viajes/${id}/incidencias`, data),
  /** UC-07: boleta final de descarga */
  registrarBoleta: (id: number, data: BoletaIn) => http.post<ViajeDetalle>(`/viajes/${id}/boleta`, data),
};

/** Portal del chofer (UC-17, UC-18) */
export const choferApi = {
  perfil: () => http.get<PerfilChofer>("/mi/perfil"),
  viajeActivo: () => http.get<ViajeDetalle | null>("/mi/viaje-activo"),
  historial: (page = 1, page_size = 25) => http.get<Page<Viaje>>("/mi/viajes", { page, page_size }),
  viaje: (id: number) => http.get<ViajeDetalle>(`/mi/viajes/${id}`),
};
