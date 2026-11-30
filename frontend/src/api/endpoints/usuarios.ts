import { http } from "../client";
import type { Page, QueryDe, RolPermisos, Usuario, UsuarioCreate, UsuarioUpdate } from "../types";

export type FiltrosUsuarios = QueryDe<"/api/usuarios">;

export const usuariosApi = {
  listar: (f: FiltrosUsuarios = {}) => http.get<Page<Usuario>>("/usuarios", f),
  obtener: (id: number) => http.get<Usuario>(`/usuarios/${id}`),
  crear: (data: UsuarioCreate) => http.post<Usuario>("/usuarios", data),
  actualizar: (id: number, data: UsuarioUpdate) => http.patch<Usuario>(`/usuarios/${id}`, data),
  resetPassword: (id: number, password_nueva: string) =>
    http.post<{ detail: string }>(`/usuarios/${id}/reset-password`, { password_nueva }),
  roles: () => http.get<RolPermisos[]>("/usuarios/roles"),
};
