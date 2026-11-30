/** Formatos en español de Bolivia: Bs 1.234,50 · 29/11/2026 */
const bs = new Intl.NumberFormat("es-BO", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const num = new Intl.NumberFormat("es-BO");

export const formatBs = (v?: number | null) => (v == null ? "—" : `Bs ${bs.format(v)}`);
export const formatNum = (v?: number | null) => (v == null ? "—" : num.format(v));
export const formatKm = (v?: number | null) => (v == null ? "—" : `${num.format(v)} Km`);
/** "7.972,20 Bs" — el importe primero, como en los diseños */
export const formatMonto = (v?: number | null, sufijo = "Bs") => (v == null ? "—" : `${bs.format(v)} ${sufijo}`);
/** "4.100 Bs" — sin decimales, para tarjetas y resúmenes */
export const formatMontoEntero = (v?: number | null, sufijo = "Bs") =>
  v == null ? "—" : `${num.format(Math.round(v))} ${sufijo}`;
export const formatDec = (v?: number | null, dec = 2) =>
  v == null ? "—" : new Intl.NumberFormat("es-BO", { minimumFractionDigits: dec, maximumFractionDigits: dec }).format(v);
export const formatPct = (v?: number | null) => (v == null ? "—" : `${bs.format(v)} %`);

export function formatFecha(v?: string | null): string {
  if (!v) return "—";
  // "YYYY-MM-DD" se interpreta como fecha local (sin desfase de zona horaria)
  const d = /^\d{4}-\d{2}-\d{2}$/.test(v) ? new Date(`${v}T00:00:00`) : new Date(v);
  return d.toLocaleDateString("es-BO", { day: "2-digit", month: "2-digit", year: "numeric" });
}

const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
/** "18 mar 2026" */
export function formatFechaCorta(v?: string | null): string {
  if (!v) return "—";
  const d = /^\d{4}-\d{2}-\d{2}$/.test(v) ? new Date(`${v}T00:00:00`) : new Date(v);
  return `${String(d.getDate()).padStart(2, "0")} ${MESES[d.getMonth()]} ${d.getFullYear()}`;
}
/** "18 De Noviembre De 2026" (como en el diseño de UC-04) */
export function formatFechaLarga(v?: string | null): string {
  if (!v) return "—";
  const d = new Date(`${v.slice(0, 10)}T00:00:00`);
  const t = d.toLocaleDateString("es-BO", { day: "2-digit", month: "long", year: "numeric" });
  return t.replace(/(^|\s)(\p{L})/gu, (_m, e, l) => e + l.toUpperCase());
}
export const nombreMes = (mes: number, anio?: number) =>
  `${["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"][mes - 1]}${anio ? ` ${anio}` : ""}`;

/** Suma días a una fecha ISO */
export function sumarDias(iso: string, dias: number): string {
  const d = new Date(`${iso}T00:00:00`);
  d.setDate(d.getDate() + dias);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

export function formatFechaHora(v?: string | null): string {
  if (!v) return "—";
  return new Date(v).toLocaleString("es-BO", { dateStyle: "short", timeStyle: "short" });
}

/** Fecha de hoy en formato del backend (YYYY-MM-DD) */
export function hoyISO(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/** Etiquetas legibles para los valores de los enums del backend */
export const ETIQUETAS: Record<string, string> = {
  // Estados de vehículo
  DISPONIBLE: "Disponible", EN_VIAJE: "En Viaje", EN_TALLER: "En Taller",
  MANTENIMIENTO_PENDIENTE: "Mant. pendiente", FUERA_DE_SERVICIO: "Fuera de servicio",
  TRACTOCAMION: "Tractocamión", SEMIRREMOLQUE: "Semirremolque Granelero", VOLQUETA: "Volqueta",
  // Viajes
  PROGRAMADO: "Programado", EN_TRANSITO: "En tránsito", CARGA_ENTREGADA: "Carga entregada",
  COMPLETADO: "Completado", LIQUIDADO: "Liquidado", ANULADO: "Anulado",
  // Conductores
  ACTIVO: "Activo", DESCANSO: "Descanso", INACTIVO: "Inactivo", LIBRE: "Vigente", ASIGNADO: "En viaje",
  POR_VENCER: "Por vencer", LICENCIA_VENCIDA: "Vencida",
  // Finanzas
  BORRADOR: "Borrador", CERRADA: "Cerrada", PENDIENTE: "Pendiente", PARCIAL: "Pago parcial", CANCELADA: "Cancelada",
  ANULADA: "Anulada", PENDIENTE_PAGO: "Pendiente de pago", PAGADA: "Pagada", ABIERTO: "Abierto", CERRADO: "Cerrado",
  VIATICOS: "Viáticos", PEAJES: "Peajes", COMBUSTIBLE: "Combustible", VIATICOS_ADICIONALES: "Viáticos adicionales",
  ALIMENTACION: "Alimentación", EMERGENCIA_RUTA: "Mantenimiento en ruta", OTRO: "Otro",
  EFECTIVO: "Efectivo", TRANSFERENCIA: "Transferencia", VALE: "Vale", CHEQUE: "Cheque", DEPOSITO: "Depósito",
  NINGUNA: "Sin saldo", PLANILLA: "En planilla",
  // Mantenimiento
  PREVENTIVO: "Preventivo", CORRECTIVO: "Correctivo", ABIERTA: "Abierta", OK: "OK", PROXIMO: "Próximo", VENCIDO: "Vencido",
  // Roles
  GERENTE: "Gerente / Propietario", ADMINISTRADOR: "Administrador", CONTADOR: "Contador", CHOFER: "Chofer",
};

export const etiqueta = (v?: string | null) => (v ? (ETIQUETAS[v] ?? v) : "—");
