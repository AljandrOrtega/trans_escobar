import { http } from "../client";
import type { LoginIn, Me, TokenOut } from "../types";

export const authApi = {
  login: (data: LoginIn) => http.post<TokenOut>("/auth/login", data),
  me: () => http.get<Me>("/auth/me"),
  cambiarPassword: (password_actual: string, password_nueva: string) =>
    http.post<{ detail: string }>("/auth/cambiar-password", { password_actual, password_nueva }),
};
