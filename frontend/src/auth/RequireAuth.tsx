import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "./AuthContext";

/** Protege una ruta: exige sesión y (opcional) alguno de los permisos indicados. */
export function RequireAuth({ permisos = [], children }: { permisos?: string[]; children: ReactNode }) {
  const { usuario, cargando, puede } = useAuth();
  const location = useLocation();
  if (cargando) return <p className="table-empty">Cargando…</p>;
  if (!usuario) return <Navigate to="/login" replace state={{ desde: location.pathname }} />;
  // Sin permiso: vuelve a la pantalla de inicio de su rol (no se muestran pantallas ajenas)
  if (!puede(...permisos)) return <Navigate to="/" replace />;
  return <>{children}</>;
}
