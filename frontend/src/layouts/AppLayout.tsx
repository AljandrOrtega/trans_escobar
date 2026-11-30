import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { ChevronRight, LogOut, Menu } from "lucide-react";
import { useAuth } from "../auth/AuthContext";
import { Logo } from "../components/Logo";
import { iniciales, nombreRol } from "../components/ui/Pills";
import { MENU_POR_ROL } from "./menu";

export function AppLayout() {
  const { usuario, logout } = useAuth();
  const navigate = useNavigate();
  const [abierto, setAbierto] = useState(false);
  if (!usuario) return null;
  const menu = MENU_POR_ROL[usuario.rol];
  const chofer = usuario.rol === "CHOFER";
  const salir = () => {
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className={`app ${abierto ? "menu-open" : ""} ${chofer ? "app-chofer" : ""}`}>
      <aside className="sidebar" onClick={() => setAbierto(false)}>
        <div className="brand">
          <Logo />
          <div>
            <div className="brand-name">TRANS. ESCOBAR</div>
            <div className="brand-tag">TRANSPORTE PESADO</div>
          </div>
        </div>
        <div className="sidebar-divider" />

        <div className="session-card">
          <div className="session-avatar">{iniciales(usuario.nombre_completo)}</div>
          <div style={{ minWidth: 0 }}>
            <div className="session-label">Sesión activa</div>
            <div className="session-name">{usuario.nombre_completo}</div>
            <div className="session-role">{nombreRol(usuario.rol)}</div>
          </div>
        </div>

        <nav className="nav-section" aria-label={menu.seccion}>
          <div className="nav-section-title">{menu.seccion}</div>
          {menu.items.map(({ ruta, titulo, icono: Icono }) => (
            <NavLink key={ruta} to={ruta} className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}>
              <Icono className="nav-icon" strokeWidth={1.8} />
              <span className="nav-text">
                <div className="nav-title">{titulo}</div>
              </span>
              <ChevronRight className="nav-chevron" />
            </NavLink>
          ))}
        </nav>

        {chofer ? (
          <div className="sidebar-footer sidebar-footer-chofer">
            <span>Portal operativo de campo</span>
            <button className="btn btn-sidebar-outline" onClick={salir}>Cerrar sesión</button>
          </div>
        ) : (
          <div className="sidebar-footer">
            {usuario.rol === "GERENTE" && (
              <button className="sidebar-logout" onClick={salir}><LogOut /> Cerrar Sesión</button>
            )}
            <strong>Panel administrativo</strong>
            <span>Trans. Escobar · {new Date().getFullYear()}</span>
          </div>
        )}
      </aside>

      <div className="main">
        <div className="mobile-bar">
          <button onClick={() => setAbierto(true)} aria-label="Abrir menú"><Menu size={22} /></button>
          <strong>TRANS. ESCOBAR</strong>
        </div>
        <Outlet />
      </div>
    </div>
  );
}
