import { keepPreviousData, useQuery } from "@tanstack/react-query";
import {
  auditoriaApi, parametrosApi, periodosApi, reportesApi, type FiltrosAuditoria, type FiltrosRentabilidad, type Rango,
} from "../api/endpoints";
import { K, useMutacion } from "./base";

const R = K.reportes;

export const useDashboardFinanciero = (r: Rango = {}) =>
  useQuery({ queryKey: [...R, "dash-fin", r], queryFn: () => reportesApi.dashboardFinanciero(r) });
export const useDashboardOperativo = () =>
  useQuery({ queryKey: [...R, "dash-op"], queryFn: reportesApi.dashboardOperativo, refetchInterval: 60_000 });
export const useAlertas = () => useQuery({ queryKey: [...R, "alertas"], queryFn: reportesApi.alertas, refetchInterval: 5 * 60_000 });
export const useConsolidado = (r: FiltrosRentabilidad = {}) => useQuery({ queryKey: [...R, "consolidado", r], queryFn: () => reportesApi.consolidado(r) });
export const useRentabilidadViajes = (r: Rango & { cliente_id?: number; vehiculo_id?: number } = {}) =>
  useQuery({ queryKey: [...R, "rent-viajes", r], queryFn: () => reportesApi.rentabilidadViajes(r) });
export const useRentabilidadClientes = (r: Rango = {}) =>
  useQuery({ queryKey: [...R, "rent-clientes", r], queryFn: () => reportesApi.rentabilidadClientes(r) });
export const useRentabilidadUnidades = (r: FiltrosRentabilidad = {}) =>
  useQuery({ queryKey: [...R, "rent-unidades", r], queryFn: () => reportesApi.rentabilidadUnidades(r) });
export const useCombustible = (r: Rango = {}) => useQuery({ queryKey: [...R, "combustible", r], queryFn: () => reportesApi.combustible(r) });
export const useKmMensual = (r: Rango = {}) => useQuery({ queryKey: [...R, "km", r], queryFn: () => reportesApi.kmMensual(r) });
export const useCuentasPorCobrar = (clienteId?: number) =>
  useQuery({ queryKey: [...R, "cxc", clienteId], queryFn: () => reportesApi.cuentasPorCobrar(clienteId) });
export const useLibroVentas = (r: Rango = {}) => useQuery({ queryKey: [...R, "libro", r], queryFn: () => reportesApi.libroVentas(r) });
export const useEstructuraCostos = (r: Rango = {}) =>
  useQuery({ queryKey: [...R, "costos", r], queryFn: () => reportesApi.estructuraCostos(r) });

// ---- Administración ----
export const usePeriodos = (anio?: number) => useQuery({ queryKey: [...K.periodos, anio], queryFn: () => periodosApi.listar(anio) });
export const useCerrarPeriodo = () =>
  useMutacion(({ anio, mes }: { anio: number; mes: number }) => periodosApi.cerrar(anio, mes), [K.periodos, K.auditoria]);
export const useReabrirPeriodo = () =>
  useMutacion(({ anio, mes, motivo }: { anio: number; mes: number; motivo: string }) =>
    periodosApi.reabrir(anio, mes, motivo), [K.periodos, K.auditoria]);
export const useParametros = () => useQuery({ queryKey: K.parametros, queryFn: parametrosApi.listar });
export const useActualizarParametro = () =>
  useMutacion(({ clave, valor }: { clave: string; valor: string }) => parametrosApi.actualizar(clave, valor), [K.parametros, K.reportes]);
export const useAuditoria = (f: FiltrosAuditoria = {}) =>
  useQuery({ queryKey: [...K.auditoria, f], queryFn: () => auditoriaApi.listar(f), placeholderData: keepPreviousData });
export const useModulosAuditoria = () =>
  useQuery({ queryKey: [...K.auditoria, "modulos"], queryFn: auditoriaApi.modulos, staleTime: 5 * 60_000 });
