import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { catalogosApi, clientesApi, divisasApi, tarifasApi, type FiltrosClientes, type FiltrosTarifas } from "../api/endpoints";
import type {
  ClienteAltaComercial, ClienteCreate, ClienteUpdate, Moneda, ProductoIn, RutaIn, TarifaAjuste, TarifaCreate, TipoCambioIn,
} from "../api/types";
import { K, useMutacion } from "./base";

// ---- Clientes (UC-05) ----
export const useClientes = (f: FiltrosClientes = {}) =>
  useQuery({ queryKey: [...K.clientes, f], queryFn: () => clientesApi.listar(f), placeholderData: keepPreviousData });
export const useCliente = (id?: number) =>
  useQuery({ queryKey: [...K.clientes, "uno", id], queryFn: () => clientesApi.obtener(id!), enabled: !!id });
export const useResumenClientes = () => useQuery({ queryKey: [...K.clientes, "resumen"], queryFn: clientesApi.resumen });
export const useAltaComercial = () =>
  useMutacion((d: ClienteAltaComercial) => clientesApi.altaComercial(d), [K.clientes, K.tarifas, K.catalogos]);
export const useCrearCliente = () => useMutacion((d: ClienteCreate) => clientesApi.crear(d), [K.clientes]);
export const useActualizarCliente = () =>
  useMutacion(({ id, data }: { id: number; data: ClienteUpdate }) => clientesApi.actualizar(id, data), [K.clientes]);

// ---- Productos y rutas ----
export const useProductos = (activo: boolean | null = true) =>
  useQuery({ queryKey: [...K.catalogos, "productos", activo], queryFn: () => catalogosApi.productos(activo), staleTime: 5 * 60_000 });
export const useRutas = (activo: boolean | null = true, q?: string) =>
  useQuery({ queryKey: [...K.catalogos, "rutas", activo, q], queryFn: () => catalogosApi.rutas(activo, q), staleTime: 5 * 60_000 });
export const useGuardarProducto = () =>
  useMutacion(({ id, data }: { id?: number; data: ProductoIn }) =>
    id ? catalogosApi.editarProducto(id, data) : catalogosApi.crearProducto(data), [K.catalogos]);
export const useGuardarRuta = () =>
  useMutacion(({ id, data }: { id?: number; data: RutaIn }) =>
    id ? catalogosApi.editarRuta(id, data) : catalogosApi.crearRuta(data), [K.catalogos]);

// ---- Tarifas (UC-25) ----
export const useTarifas = (f: FiltrosTarifas = {}) =>
  useQuery({ queryKey: [...K.tarifas, f], queryFn: () => tarifasApi.listar(f), placeholderData: keepPreviousData });
export const useCrearTarifa = () => useMutacion((d: TarifaCreate) => tarifasApi.crear(d), [K.tarifas, K.clientes]);
export const useAjustarTarifa = () =>
  useMutacion(({ id, data }: { id: number; data: TarifaAjuste }) => tarifasApi.ajustar(id, data), [K.tarifas, K.clientes]);
export const useDesactivarTarifa = () => useMutacion((id: number) => tarifasApi.desactivar(id), [K.tarifas, K.clientes]);

// ---- Tipo de cambio (UC-13) ----
export const useTipoCambioVigente = (moneda: Moneda = "USD") =>
  useQuery({ queryKey: [...K.divisas, "vigente", moneda], queryFn: () => divisasApi.vigente(moneda) });
export const useHistorialTipoCambio = (moneda: Moneda = "USD") =>
  useQuery({ queryKey: [...K.divisas, "historial", moneda], queryFn: () => divisasApi.historial(moneda) });
export const useRegistrarTipoCambio = () => useMutacion((d: TipoCambioIn) => divisasApi.registrar(d), [K.divisas]);
