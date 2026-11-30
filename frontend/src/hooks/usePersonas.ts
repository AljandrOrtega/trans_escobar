import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { conductoresApi, usuariosApi, type FiltrosConductores, type FiltrosUsuarios } from "../api/endpoints";
import type { ConductorCreate, ConductorUpdate, UsuarioCreate, UsuarioUpdate } from "../api/types";
import { K, useMutacion } from "./base";

// ---- Usuarios (UC-02) ----
export const useUsuarios = (f: FiltrosUsuarios = {}) =>
  useQuery({ queryKey: [...K.usuarios, f], queryFn: () => usuariosApi.listar(f), placeholderData: keepPreviousData });
export const useRoles = () => useQuery({ queryKey: [...K.usuarios, "roles"], queryFn: usuariosApi.roles, staleTime: Infinity });
export const useCrearUsuario = () => useMutacion((d: UsuarioCreate) => usuariosApi.crear(d), [K.usuarios]);
export const useActualizarUsuario = () =>
  useMutacion(({ id, data }: { id: number; data: UsuarioUpdate }) => usuariosApi.actualizar(id, data), [K.usuarios]);
export const useResetPassword = () =>
  useMutacion(({ id, password }: { id: number; password: string }) => usuariosApi.resetPassword(id, password), []);

// ---- Conductores (UC-04) ----
export const useConductores = (f: FiltrosConductores = {}) =>
  useQuery({ queryKey: [...K.conductores, "lista", f], queryFn: () => conductoresApi.listar(f), placeholderData: keepPreviousData });
export const useResumenConductores = () =>
  useQuery({ queryKey: [...K.conductores, "resumen"], queryFn: conductoresApi.resumen });
export const useConductor = (id?: number) =>
  useQuery({ queryKey: [...K.conductores, id], queryFn: () => conductoresApi.obtener(id!), enabled: !!id });
export const useHistorialConductor = (id?: number, page = 1) =>
  useQuery({ queryKey: [...K.conductores, id, "viajes", page], queryFn: () => conductoresApi.historial(id!, page), enabled: !!id });
export const useCrearConductor = () => useMutacion((d: ConductorCreate) => conductoresApi.crear(d), [K.conductores, K.reportes]);
export const useActualizarConductor = () =>
  useMutacion(({ id, data }: { id: number; data: ConductorUpdate }) => conductoresApi.actualizar(id, data), [K.conductores, K.reportes]);
