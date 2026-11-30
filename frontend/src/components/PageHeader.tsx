import type { ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

interface Props {
  ruta: string;          // "Administración / Usuarios y roles"
  titulo: string;
  descripcion?: ReactNode;
  /** Botones a la izquierda del cierre de sesión (o a la derecha si `accionesAlFinal`) */
  acciones?: ReactNode;
  accionesAlFinal?: boolean;
  /** "completo" = "Cerrar Sesión / Volver al Login", "corto" = "Cerrar Sesión", false = sin botón */
  salir?: "completo" | "corto" | false;
  /** Contenido a la derecha en lugar del botón de salida (p. ej. el estado del chofer) */
  lateral?: ReactNode;
}

/** Encabezado blanco de cada pantalla con migas de pan, acciones y cierre de sesión. */
export function PageHeader({ ruta, titulo, descripcion, acciones, accionesAlFinal, salir = "completo", lateral }: Props) {
  const { logout, usuario } = useAuth();
  // El gerente y el chofer cierran sesión desde la barra lateral: no se repite el botón aquí
  if (usuario && (usuario.rol === "GERENTE" || usuario.rol === "CHOFER")) salir = false;
  const navigate = useNavigate();
  const boton = salir && (
    <button
      className="logout-btn"
      onClick={() => {
        logout();
        navigate("/login", { replace: true });
      }}
    >
      <strong>Cerrar Sesión</strong>
      {salir === "completo" && " / Volver al Login"}
    </button>
  );
  return (
    <header className="page-header">
      <div className="page-header-text">
        <div className="eyebrow">{ruta}</div>
        <h1 className="page-title">
          {titulo}
        </h1>
        {descripcion && <p className="page-desc">{descripcion}</p>}
      </div>
      <div className="page-header-actions">
        {accionesAlFinal ? <>{boton}{acciones}</> : <>{acciones}{boton}</>}
        {lateral}
      </div>
    </header>
  );
}
