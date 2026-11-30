import type { LucideIcon } from "lucide-react";
import {
  Building2, FileText, Gauge, LayoutGrid, ReceiptText, Sheet, Truck, UserCheck, Users, Wallet, Wrench, Hammer,
  ClipboardList, Receipt, CalendarCheck, SlidersHorizontal, MapPinned,
} from "lucide-react";
import type { Rol } from "../api/types";
import { P } from "../auth/permisos";

export interface ItemMenu {
  ruta: string;
  titulo: string;
  icono: LucideIcon;
  permisos: string[];  // basta con tener uno (la ruta queda protegida aunque se escriba a mano)
}

export interface MenuRol {
  seccion: string;
  items: ItemMenu[];
}

// ---- Pantallas ----
const usuarios: ItemMenu = { ruta: "/usuarios", titulo: "Gestión de Usuarios y Roles", icono: Users, permisos: [P.USUARIOS] };
const flota: ItemMenu = { ruta: "/vehiculos", titulo: "Catálogo de Flota", icono: Truck, permisos: [P.FLOTA_VER] };
const conductores: ItemMenu = { ruta: "/conductores", titulo: "Conductores y Licencias", icono: UserCheck, permisos: [P.CONDUCTORES_VER] };
const viajes: ItemMenu = { ruta: "/viajes", titulo: "Viajes y Viáticos", icono: LayoutGrid, permisos: [P.VIAJES_VER] };
const gastos: ItemMenu = { ruta: "/gastos", titulo: "Gastos Operativos", icono: Wallet, permisos: [P.GASTOS_VER] };
const boletas: ItemMenu = { ruta: "/boletas", titulo: "Boletas de Descarga", icono: ReceiptText, permisos: [P.BOLETAS] };
const alertas: ItemMenu = { ruta: "/mantenimiento/alertas", titulo: "Alertas de Mantenimiento", icono: Wrench, permisos: [P.MANT_VER] };
const ordenes: ItemMenu = { ruta: "/mantenimiento/ordenes", titulo: "Órdenes de Taller", icono: Hammer, permisos: [P.MANT_VER] };
const clientes: ItemMenu = { ruta: "/clientes", titulo: "Clientes y Tarifas por Grano", icono: Building2, permisos: [P.CLIENTES_VER] };
const planillaViajes: ItemMenu = { ruta: "/planilla-viajes", titulo: "Planilla de Viajes", icono: Sheet, permisos: [P.VIAJES_VER] };
const sueldos: ItemMenu = { ruta: "/planillas", titulo: "Planilla de Sueldos", icono: FileText, permisos: [P.PLANILLAS_VER] };
const costos: ItemMenu = { ruta: "/mantenimiento/costos", titulo: "Costos de Mantenimiento", icono: Wrench, permisos: [P.MANT_VER] };
const liquidaciones: ItemMenu = { ruta: "/liquidaciones", titulo: "Liquidación de Fletes", icono: ClipboardList, permisos: [P.LIQ_VER] };
const facturacion: ItemMenu = { ruta: "/facturas", titulo: "Facturación y Cobros", icono: Receipt, permisos: [P.FACTURAS_VER] };
const dashboard: ItemMenu = { ruta: "/dashboard", titulo: "Dashboard de Rentabilidad", icono: Sheet, permisos: [P.REP_RENTABILIDAD] };
const auditoria: ItemMenu = { ruta: "/auditoria", titulo: "Bitácora de Auditoría", icono: ReceiptText, permisos: [P.AUDITORIA] };
const misViaticos: ItemMenu = { ruta: "/mi-viaje", titulo: "Mis Viáticos y Rutas", icono: Wallet, permisos: [P.PORTAL_CHOFER] };
const odometro: ItemMenu = { ruta: "/odometro", titulo: "Control de Odómetro", icono: Gauge, permisos: [P.PORTAL_CHOFER] };
const periodos: ItemMenu = { ruta: "/periodos", titulo: "Cierre Contable", icono: CalendarCheck, permisos: [P.PERIODOS_VER] };
const catalogos: ItemMenu = { ruta: "/catalogos", titulo: "Productos y Rutas", icono: MapPinned, permisos: [P.CATALOGOS] };
const parametros: ItemMenu = { ruta: "/parametros", titulo: "Parámetros del Sistema", icono: SlidersHorizontal, permisos: [P.PARAMETROS] };

/**
 * Menú lateral por rol (RU-SIS-02), en el mismo orden que los diseños de Figma.
 * Liquidación (UC-26) y Facturación (UC-27) no tienen diseño: siguen el mismo estilo porque el contador
 * las necesita para cerrar el ciclo del viaje.
 */
export const MENU_POR_ROL: Record<Rol, MenuRol> = {
  ADMINISTRADOR: {
    seccion: "Administración",
    // UC-23: el Administrador es actor secundario de la auditoría
    items: [usuarios, flota, conductores, viajes, gastos, boletas, alertas, ordenes, clientes, catalogos, planillaViajes, auditoria],
  },
  CONTADOR: {
    seccion: "Contabilidad y comercial",
    items: [clientes, catalogos, boletas, { ...gastos, titulo: "Gastos y Costos" }, sueldos, costos, planillaViajes, liquidaciones, facturacion, periodos],
  },
  GERENTE: {
    // Gerencia aprueba pagos de planilla, reabre liquidaciones y meses, y consulta flota, costos y cobranza
    seccion: "Dirección ejecutiva",
    items: [dashboard, { ...usuarios, titulo: "Gestión de Usuarios" }, planillaViajes, flota, alertas, costos, sueldos, liquidaciones,
      facturacion, periodos, parametros, auditoria],
  },
  CHOFER: { seccion: "Portal del chofer", items: [misViaticos, odometro] },
};

/** Todas las pantallas (sin repetir) para declarar las rutas. */
export const PANTALLAS: ItemMenu[] = [
  ...new Map(Object.values(MENU_POR_ROL).flatMap((m) => m.items).map((i) => [i.ruta, i])).values(),
];

/** Pantalla de inicio de cada rol. */
export const INICIO_POR_ROL: Record<Rol, string> = {
  ADMINISTRADOR: "/usuarios",
  CONTADOR: "/clientes",
  GERENTE: "/dashboard",
  CHOFER: "/mi-viaje",
};
