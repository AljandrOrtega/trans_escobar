import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { mantenimientoApi, vehiculosApi, type FiltrosCostos, type FiltrosOrdenes, type FiltrosVehiculos } from "../api/endpoints";
import type {
  CambioEstadoVehiculo, CierreOrden, ComponenteIn, ComponenteUpdate, OrdenTrabajoCreate, TipoComponente,
  VehiculoCreate, VehiculoUpdate,
} from "../api/types";
import { K, useMutacion } from "./base";

const afectaFlota = [K.vehiculos, K.mantenimiento, K.reportes];

export const useVehiculos = (f: FiltrosVehiculos = {}) =>
  useQuery({ queryKey: [...K.vehiculos, "lista", f], queryFn: () => vehiculosApi.listar(f), placeholderData: keepPreviousData });
export const useResumenFlota = () => useQuery({ queryKey: [...K.vehiculos, "resumen"], queryFn: vehiculosApi.resumen });
export const useVehiculo = (id?: number) =>
  useQuery({ queryKey: [...K.vehiculos, id], queryFn: () => vehiculosApi.obtener(id!), enabled: !!id });
export const useLecturasVehiculo = (id?: number, page = 1) =>
  useQuery({ queryKey: [...K.vehiculos, id, "lecturas", page], queryFn: () => vehiculosApi.lecturas(id!, page), enabled: !!id });

export const useCrearVehiculo = () => useMutacion((d: VehiculoCreate) => vehiculosApi.crear(d), afectaFlota);
export const useActualizarVehiculo = () =>
  useMutacion(({ id, data }: { id: number; data: VehiculoUpdate }) => vehiculosApi.actualizar(id, data), afectaFlota);
export const useCambiarEstadoVehiculo = () =>
  useMutacion(({ id, data }: { id: number; data: CambioEstadoVehiculo }) => vehiculosApi.cambiarEstado(id, data), afectaFlota);
export const useAgregarComponente = () =>
  useMutacion(({ id, data }: { id: number; data: ComponenteIn }) => vehiculosApi.agregarComponente(id, data), afectaFlota);
export const useActualizarComponente = () =>
  useMutacion(
    ({ id, componenteId, data }: { id: number; componenteId: number; data: ComponenteUpdate }) =>
      vehiculosApi.actualizarComponente(id, componenteId, data),
    afectaFlota,
  );

// ---- Mantenimiento ----
export const useAlertasMantenimiento = (tipo?: TipoComponente, q?: string) =>
  useQuery({ queryKey: [...K.mantenimiento, "alertas", tipo, q], queryFn: () => mantenimientoApi.alertas(tipo, q),
    placeholderData: keepPreviousData });
export const useResumenAlertas = () =>
  useQuery({ queryKey: [...K.mantenimiento, "alertas-resumen"], queryFn: mantenimientoApi.resumenAlertas });
export const useOrdenesTrabajo = (f: FiltrosOrdenes = {}) =>
  useQuery({ queryKey: [...K.mantenimiento, "ordenes", f], queryFn: () => mantenimientoApi.listarOrdenes(f), placeholderData: keepPreviousData });
export const useOrdenTrabajo = (id?: number) =>
  useQuery({ queryKey: [...K.mantenimiento, "orden", id], queryFn: () => mantenimientoApi.obtenerOrden(id!), enabled: !!id });
export const useCostosMantenimiento = (f: FiltrosCostos = {}) =>
  useQuery({ queryKey: [...K.mantenimiento, "costos", f], queryFn: () => mantenimientoApi.costos(f) });
export const useCostosProveedores = (desde?: string, hasta?: string) =>
  useQuery({ queryKey: [...K.mantenimiento, "proveedores", desde, hasta], queryFn: () => mantenimientoApi.costosProveedores(desde, hasta) });

export const useCrearOrdenTrabajo = () => useMutacion((d: OrdenTrabajoCreate) => mantenimientoApi.crearOrden(d), afectaFlota);
export const useCerrarOrdenTrabajo = () =>
  useMutacion(({ id, data }: { id: number; data: CierreOrden }) => mantenimientoApi.cerrarOrden(id, data), afectaFlota);
