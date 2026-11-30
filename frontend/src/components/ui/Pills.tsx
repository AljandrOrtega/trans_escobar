import type { EstadoViaje, EstadoVehiculo, Rol } from "../../api/types";
import { etiqueta } from "../../utils/format";

const ROL_CLASE: Record<Rol, string> = {
  GERENTE: "pill-purple",
  ADMINISTRADOR: "pill-blue",
  CONTADOR: "pill-amber",
  CHOFER: "pill-teal",
};
const ROL_CORTO: Record<Rol, string> = { GERENTE: "Gerente", ADMINISTRADOR: "Administrador", CONTADOR: "Contador", CHOFER: "Chofer" };

export const nombreRol = (rol: Rol) => ROL_CORTO[rol];

export function RolPill({ rol }: { rol: Rol }) {
  return <span className={`pill ${ROL_CLASE[rol]}`}>{ROL_CORTO[rol]}</span>;
}

export function ActivoPill({ activo }: { activo: boolean }) {
  return <span className={`pill pill-dot ${activo ? "pill-green" : "pill-slate"}`}>{activo ? "Activo" : "Inactivo"}</span>;
}

const ESTADO_VEH: Record<EstadoVehiculo, string> = {
  DISPONIBLE: "pill-green",
  EN_VIAJE: "pill-blue",
  EN_TALLER: "pill-orange",
  MANTENIMIENTO_PENDIENTE: "pill-orange",
  FUERA_DE_SERVICIO: "pill-slate",
};

export function EstadoVehiculoPill({ estado }: { estado: EstadoVehiculo }) {
  return <span className={`pill pill-dot ${ESTADO_VEH[estado]}`}>{etiqueta(estado)}</span>;
}

export function iniciales(nombre: string): string {
  const p = nombre.trim().split(/\s+/);
  return ((p[0]?.[0] ?? "") + (p.length > 1 ? p[p.length - 1][0] : (p[0]?.[1] ?? ""))).toUpperCase();
}

/** Estado del viaje como en la planilla general (UC-10). */
const ESTADO_VIAJE: Record<EstadoViaje, [string, string]> = {
  PROGRAMADO: ["pill-slate", "Programado"],
  EN_TRANSITO: ["pill-plain", "En Tránsito"],
  CARGA_ENTREGADA: ["pill-teal", "En Destino"],
  COMPLETADO: ["pill-green", "Completado"],
  LIQUIDADO: ["pill-purple", "Liquidado"],
  ANULADO: ["pill-red", "Anulado"],
};

export function EstadoViajePill({ estado }: { estado: EstadoViaje }) {
  const [clase, texto] = ESTADO_VIAJE[estado];
  return <span className={`pill pill-dot ${clase}`}>{texto}</span>;
}

/** Vigencia de licencia y disponibilidad (UC-04). */
const DISPONIBILIDAD: Record<string, [string, string]> = {
  LIBRE: ["pill-green", "Vigente / Disponible"],
  ASIGNADO: ["pill-blue", "En Viaje"],
  POR_VENCER: ["pill-amber", "Por Vencer"],
  LICENCIA_VENCIDA: ["pill-red", "Licencia Vencida / No Autorizado"],
  DESCANSO: ["pill-slate", "En Descanso"],
  INACTIVO: ["pill-slate", "Inactivo"],
};

export function DisponibilidadPill({ valor }: { valor: string }) {
  const [clase, texto] = DISPONIBILIDAD[valor] ?? ["pill-slate", valor];
  return <span className={`pill pill-dot ${clase}`}>{texto}</span>;
}

/** Tipo de grano / producto con color estable por nombre (UC-05, UC-06). */
const COLORES_GRANO = ["pill-green", "pill-amber", "pill-orange", "pill-slate", "pill-teal", "pill-purple"];
export function GranoPill({ nombre }: { nombre: string }) {
  const n = nombre.toLowerCase();
  const clase = n.includes("soya") ? "pill-green" : n.includes("maíz") || n.includes("maiz") ? "pill-amber"
    : n.includes("sorgo") ? "pill-orange" : n.includes("cereal") ? "pill-slate"
    : COLORES_GRANO[[...n].reduce((a, c) => a + c.charCodeAt(0), 0) % COLORES_GRANO.length];
  return <span className={`pill pill-sq ${clase}`}>{nombre}</span>;
}

export function TipoMantPill({ tipo }: { tipo: string }) {
  return <span className={`pill pill-sq ${tipo === "PREVENTIVO" ? "pill-blue" : "pill-orange"}`}>{etiqueta(tipo)}</span>;
}
