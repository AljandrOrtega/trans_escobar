import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { tokenStore } from "../api/client";
import { authApi } from "../api/endpoints";
import type { Rol, UsuarioSesion } from "../api/types";

interface AuthState {
  usuario: UsuarioSesion | null;
  permisos: string[];
  conductorId: number | null;
  cargando: boolean;
  /** Mensaje cuando la sesión expiró (para mostrarlo en el login) */
  aviso: string | null;
  login: (usuario: string, password: string, recordar?: boolean) => Promise<void>;
  logout: () => void;
  /** true si el usuario tiene AL MENOS uno de los permisos */
  puede: (...permisos: string[]) => boolean;
  esRol: (...roles: Rol[]) => boolean;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [permisos, setPermisos] = useState<string[]>([]);
  const [conductorId, setConductorId] = useState<number | null>(null);
  const [cargando, setCargando] = useState(true);
  const [aviso, setAviso] = useState<string | null>(null);

  const limpiar = useCallback(() => {
    tokenStore.clear();
    setUsuario(null);
    setPermisos([]);
    setConductorId(null);
    qc.clear();
  }, [qc]);

  // Al abrir la app: si hay token guardado, recupera la sesión
  useEffect(() => {
    if (!tokenStore.get()) {
      setCargando(false);
      return;
    }
    authApi
      .me()
      .then((me) => {
        setUsuario(me.usuario);
        setPermisos(me.permisos);
        setConductorId(me.conductor_id ?? null);
      })
      .catch(() => limpiar())
      .finally(() => setCargando(false));
  }, [limpiar]);

  // Si cualquier petición devuelve 401, se cierra la sesión
  useEffect(() => {
    const onExpired = (e: Event) => {
      setAviso((e as CustomEvent<string>).detail ?? "La sesión expiró");
      limpiar();
    };
    window.addEventListener("auth:expired", onExpired);
    return () => window.removeEventListener("auth:expired", onExpired);
  }, [limpiar]);

  const login = useCallback(async (u: string, p: string, recordar = false) => {
    const res = await authApi.login({ usuario: u, password: p });
    tokenStore.set(res.access_token, recordar);
    setUsuario(res.usuario);
    setPermisos(res.permisos);
    setConductorId(res.conductor_id ?? null);
    setAviso(null);
  }, []);

  const value = useMemo<AuthState>(
    () => ({
      usuario,
      permisos,
      conductorId,
      cargando,
      aviso,
      login,
      logout: limpiar,
      puede: (...ps) => ps.length === 0 || ps.some((p) => permisos.includes(p)),
      esRol: (...roles) => !!usuario && roles.includes(usuario.rol),
    }),
    [usuario, permisos, conductorId, cargando, aviso, login, limpiar],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth debe usarse dentro de <AuthProvider>");
  return ctx;
}
