import { keepPreviousData, useQuery } from "@tanstack/react-query";
import {
  facturasApi, gastosApi, liquidacionesApi, planillasApi, type FiltrosFacturas, type FiltrosGastos,
  type FiltrosLiquidaciones,
} from "../api/endpoints";
import type {
  AjusteDetalle, FacturaCreate, GastoCreate, GastoUpdate, LiquidacionCreate, LiquidacionIn, PagoIn,
} from "../api/types";
import { K, useMutacion } from "./base";

// ---- Gastos (UC-14) ----
export const useGastos = (f: FiltrosGastos = {}) =>
  useQuery({ queryKey: [...K.gastos, f], queryFn: () => gastosApi.listar(f), placeholderData: keepPreviousData });
export const useResumenGastos = () => useQuery({ queryKey: [...K.gastos, "resumen"], queryFn: () => gastosApi.resumen() });
const afectaGastos = [K.gastos, K.liquidaciones, K.reportes];
export const useCrearGasto = () => useMutacion((d: GastoCreate) => gastosApi.crear(d), afectaGastos);
export const useActualizarGasto = () =>
  useMutacion(({ id, data }: { id: number; data: GastoUpdate }) => gastosApi.actualizar(id, data), afectaGastos);
export const useEliminarGasto = () => useMutacion((id: number) => gastosApi.eliminar(id), afectaGastos);

// ---- Liquidaciones (UC-12, UC-26) ----
const afectaLiq = [K.liquidaciones, K.viajes, K.facturas, K.reportes];
export const useLiquidaciones = (f: FiltrosLiquidaciones = {}) =>
  useQuery({ queryKey: [...K.liquidaciones, "lista", f], queryFn: () => liquidacionesApi.listar(f), placeholderData: keepPreviousData });
export const useLiquidacion = (id?: number) =>
  useQuery({ queryKey: [...K.liquidaciones, id], queryFn: () => liquidacionesApi.obtener(id!), enabled: !!id });
export const useLiquidacionDeViaje = (viajeId?: number) =>
  useQuery({ queryKey: [...K.liquidaciones, "viaje", viajeId], queryFn: () => liquidacionesApi.porViaje(viajeId!),
    enabled: !!viajeId, retry: false });
/** Recalcula en vivo mientras el contador escribe merma/retenciones (no guarda nada). */
export const usePreviewLiquidacion = (data?: LiquidacionCreate) =>
  useQuery({ queryKey: [...K.liquidaciones, "preview", data], queryFn: () => liquidacionesApi.preview(data!),
    enabled: !!data?.viaje_id, retry: false, placeholderData: keepPreviousData });
export const useCrearLiquidacion = () => useMutacion((d: LiquidacionCreate) => liquidacionesApi.crear(d), afectaLiq);
export const useActualizarLiquidacion = () =>
  useMutacion(({ id, data }: { id: number; data: LiquidacionIn }) => liquidacionesApi.actualizar(id, data), afectaLiq);
export const useCerrarLiquidacion = () => useMutacion((id: number) => liquidacionesApi.cerrar(id), afectaLiq);
export const useReabrirLiquidacion = () =>
  useMutacion(({ id, motivo }: { id: number; motivo: string }) => liquidacionesApi.reabrir(id, motivo), afectaLiq);

// ---- Facturación (UC-27) ----
const afectaFact = [K.facturas, K.reportes];
export const useFacturas = (f: FiltrosFacturas = {}) =>
  useQuery({ queryKey: [...K.facturas, "lista", f], queryFn: () => facturasApi.listar(f), placeholderData: keepPreviousData });
export const usePendientesFacturar = (clienteId?: number, page = 1) =>
  useQuery({ queryKey: [...K.facturas, "pendientes", clienteId, page], queryFn: () => facturasApi.pendientes(clienteId, page) });
export const useFactura = (id?: number) =>
  useQuery({ queryKey: [...K.facturas, id], queryFn: () => facturasApi.obtener(id!), enabled: !!id });
export const useCrearFactura = () => useMutacion((d: FacturaCreate) => facturasApi.crear(d), afectaFact);
export const useRegistrarPago = () =>
  useMutacion(({ id, data }: { id: number; data: PagoIn }) => facturasApi.registrarPago(id, data), afectaFact);
export const useAnularFactura = () =>
  useMutacion(({ id, motivo }: { id: number; motivo: string }) => facturasApi.anular(id, motivo), afectaFact);

// ---- Planilla (UC-15) ----
export const usePlanillas = (anio?: number) =>
  useQuery({ queryKey: [...K.planillas, "lista", anio], queryFn: () => planillasApi.listar(anio) });
export const usePlanilla = (id?: number) =>
  useQuery({ queryKey: [...K.planillas, id], queryFn: () => planillasApi.obtener(id!), enabled: !!id });
const afectaPlan = [K.planillas, K.reportes];
export const useGenerarPlanilla = () =>
  useMutacion(({ anio, mes }: { anio: number; mes: number }) => planillasApi.generar(anio, mes), afectaPlan);
export const useAjustarPlanilla = () =>
  useMutacion(({ id, detalleId, data }: { id: number; detalleId: number; data: AjusteDetalle }) =>
    planillasApi.ajustar(id, detalleId, data), afectaPlan);
export const useAprobarDetallePlanilla = () =>
  useMutacion(({ id, detalleId, aprobado }: { id: number; detalleId: number; aprobado: boolean }) =>
    planillasApi.aprobarDetalle(id, detalleId, aprobado), afectaPlan);
export const useAprobarPlanilla = () => useMutacion((id: number) => planillasApi.aprobar(id), afectaPlan);
export const usePagarPlanilla = () => useMutacion((id: number) => planillasApi.pagar(id), afectaPlan);
