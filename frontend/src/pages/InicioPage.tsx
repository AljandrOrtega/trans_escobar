import { Navigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { INICIO_POR_ROL } from "../layouts/menu";

/** Al entrar, cada rol va a su pantalla principal: el gerente al dashboard, el chofer a su ruta. */
export function InicioPage() {
  const { usuario } = useAuth();
  return <Navigate to={usuario ? INICIO_POR_ROL[usuario.rol] : "/login"} replace />;
}
