import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { choferApi, viajesApi, type FiltrosViajes } from "../api/endpoints";
import type { BoletaIn, FondoIn, IncidenciaIn, LecturaIn, ViajeCreate, ViajeUpdate } from "../api/types";
import { K, useMutacion } from "./base";

// Un cambio en un viaje mueve estados de camiones, choferes, alertas y tableros
const afectaViajes = [K.viajes, K.vehiculos, K.conductores, K.chofer, K.mantenimiento, K.reportes];

export const useViajes = (f: FiltrosViajes = {}) =>
  useQuery({ queryKey: [...K.viajes, "lista", f], queryFn: () => viajesApi.listar(f), placeholderData: keepPreviousData });
export const useViajesEnCurso = () =>
  useQuery({ queryKey: [...K.viajes, "en-curso"], queryFn: viajesApi.enCurso, refetchInterval: 60_000 });
export const useViaje = (id?: number) =>
  useQuery({ queryKey: [...K.viajes, id], queryFn: () => viajesApi.obtener(id!), enabled: !!id });
export const useLecturasViaje = (id?: number) =>
  useQuery({ queryKey: [...K.viajes, id, "lecturas"], queryFn: () => viajesApi.lecturas(id!), enabled: !!id });

export const useCrearViaje = () => useMutacion((d: ViajeCreate) => viajesApi.crear(d), afectaViajes);
export const useActualizarViaje = () =>
  useMutacion(({ id, data }: { id: number; data: ViajeUpdate }) => viajesApi.actualizar(id, data), afectaViajes);
export const useAnularViaje = () =>
  useMutacion(({ id, motivo }: { id: number; motivo: string }) => viajesApi.anular(id, motivo), afectaViajes);
export const useAgregarFondo = () =>
  useMutacion(({ id, data }: { id: number; data: FondoIn }) => viajesApi.agregarFondo(id, data), afectaViajes);
export const useRegistrarLectura = () =>
  useMutacion(({ id, data }: { id: number; data: LecturaIn }) => viajesApi.registrarLectura(id, data), afectaViajes);
export const useMarcarEntrega = () => useMutacion((id: number) => viajesApi.marcarEntrega(id), afectaViajes);
export const useRegistrarIncidencia = () =>
  useMutacion(({ id, data }: { id: number; data: IncidenciaIn }) => viajesApi.registrarIncidencia(id, data), afectaViajes);
export const useRegistrarBoleta = () =>
  useMutacion(({ id, data }: { id: number; data: BoletaIn }) => viajesApi.registrarBoleta(id, data), afectaViajes);

// ---- Portal del chofer ----
export const usePerfilChofer = () => useQuery({ queryKey: [...K.chofer, "perfil"], queryFn: choferApi.perfil });
export const useMiViajeActivo = () =>
  useQuery({ queryKey: [...K.chofer, "activo"], queryFn: choferApi.viajeActivo, refetchInterval: 120_000 });
export const useMiHistorial = (page = 1) =>
  useQuery({ queryKey: [...K.chofer, "historial", page], queryFn: () => choferApi.historial(page) });
