import { useMutation, useQueryClient, type QueryKey } from "@tanstack/react-query";
import type { ApiError } from "../api/client";

/**
 * Mutación que, al terminar bien, refresca las consultas indicadas.
 * Ej.: después de crear un viaje se recargan "viajes", "vehiculos" y "conductores"
 * para que la UI muestre los nuevos estados sin recargar la página.
 */
export function useMutacion<TData, TVars>(fn: (vars: TVars) => Promise<TData>, invalidar: QueryKey[]) {
  const qc = useQueryClient();
  return useMutation<TData, ApiError, TVars>({
    mutationFn: fn,
    onSuccess: async () => {
      await Promise.all(invalidar.map((queryKey) => qc.invalidateQueries({ queryKey })));
    },
  });
}

// Claves raíz de caché. Invalidar ["viajes"] refresca todas las consultas de viajes.
export const K = {
  me: ["me"],
  usuarios: ["usuarios"],
  vehiculos: ["vehiculos"],
  mantenimiento: ["mantenimiento"],
  conductores: ["conductores"],
  clientes: ["clientes"],
  catalogos: ["catalogos"],
  tarifas: ["tarifas"],
  divisas: ["divisas"],
  viajes: ["viajes"],
  chofer: ["chofer"],
  gastos: ["gastos"],
  liquidaciones: ["liquidaciones"],
  facturas: ["facturas"],
  planillas: ["planillas"],
  reportes: ["reportes"],
  periodos: ["periodos"],
  parametros: ["parametros"],
  auditoria: ["auditoria"],
} as const;
