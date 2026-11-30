import type { ComponentType } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { RequireAuth } from "./auth/RequireAuth";
import { AppLayout } from "./layouts/AppLayout";
import { PANTALLAS } from "./layouts/menu";
import { ClientesPage } from "./pages/ClientesPage";
import { ConductoresPage } from "./pages/ConductoresPage";
import { InicioPage } from "./pages/InicioPage";
import { LoginPage } from "./pages/LoginPage";
import { PendientePage } from "./pages/PendientePage";
import { UsuariosPage } from "./pages/UsuariosPage";
import { VehiculosPage } from "./pages/VehiculosPage";
import { ViajesPage } from "./pages/ViajesPage";
import { AlertasMantenimientoPage } from "./pages/AlertasMantenimientoPage";
import { AuditoriaPage } from "./pages/AuditoriaPage";
import { BoletaPage } from "./pages/BoletaPage";
import { CostosMantenimientoPage } from "./pages/CostosMantenimientoPage";
import { DashboardPage } from "./pages/DashboardPage";
import { FacturacionPage } from "./pages/FacturacionPage";
import { GastosPage } from "./pages/GastosPage";
import { LiquidacionesPage } from "./pages/LiquidacionesPage";
import { OrdenesTallerPage } from "./pages/OrdenesTallerPage";
import { PlanillaSueldosPage } from "./pages/PlanillaSueldosPage";
import { PlanillaViajesPage } from "./pages/PlanillaViajesPage";
import { MisViaticosPage } from "./pages/chofer/MisViaticosPage";
import { OdometroPage } from "./pages/chofer/OdometroPage";
import { CatalogosPage } from "./pages/CatalogosPage";
import { ParametrosPage } from "./pages/ParametrosPage";
import { PeriodosPage } from "./pages/PeriodosPage";

const PAGINAS: Record<string, ComponentType> = {
  "/usuarios": UsuariosPage,
  "/vehiculos": VehiculosPage,
  "/conductores": ConductoresPage,
  "/clientes": ClientesPage,
  "/viajes": ViajesPage,
  "/gastos": GastosPage,
  "/boletas": BoletaPage,
  "/mantenimiento/alertas": AlertasMantenimientoPage,
  "/mantenimiento/ordenes": OrdenesTallerPage,
  "/mantenimiento/costos": CostosMantenimientoPage,
  "/planilla-viajes": PlanillaViajesPage,
  "/planillas": PlanillaSueldosPage,
  "/liquidaciones": LiquidacionesPage,
  "/facturas": FacturacionPage,
  "/dashboard": DashboardPage,
  "/auditoria": AuditoriaPage,
  "/mi-viaje": MisViaticosPage,
  "/odometro": OdometroPage,
  "/periodos": PeriodosPage,
  "/parametros": ParametrosPage,
  "/catalogos": CatalogosPage,
};

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<RequireAuth><AppLayout /></RequireAuth>}>
        <Route path="/" element={<InicioPage />} />
        {PANTALLAS.map(({ ruta, permisos }) => {
          const Pagina = PAGINAS[ruta] ?? PendientePage;
          return <Route key={ruta} path={ruta} element={<RequireAuth permisos={permisos}><Pagina /></RequireAuth>} />;
        })}
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
