import { useMemo, useState, type FormEvent } from "react";
import { ReceiptText, Sheet, UsersRound } from "lucide-react";
import type { AccionAuditoria, Auditoria } from "../api/types";
import { PageHeader } from "../components/PageHeader";
import { iniciales, nombreRol } from "../components/ui/Pills";
import { useUsuarios } from "../hooks/usePersonas";
import { useAuditoria, useModulosAuditoria } from "../hooks/useReportes";

const MODULOS: Record<string, string> = {
  viajes: "Despachos", mantenimiento: "Taller", liquidaciones: "Liquidación", flota: "Flota", gastos: "Gastos",
  usuarios: "Usuarios", conductores: "Conductores", clientes: "Clientes", tarifas: "Tarifas", planillas: "Planillas",
  facturacion: "Facturación", divisas: "Divisas", periodos: "Periodos", parametros: "Parámetros", catalogos: "Catálogos",
  seguridad: "Seguridad",
};
const ACCIONES: Record<AccionAuditoria, [string, string]> = {
  CREAR: ["Creación", "a-blue"], MODIFICAR: ["Modificación", "a-blue"], ELIMINAR: ["Eliminación", "a-red"],
  ANULAR: ["Anulación", "a-red"], CERRAR: ["Cierre contable", "a-blue"], REABRIR: ["Reapertura", "a-amber"],
  APROBAR: ["Aprobación", "a-green"], LOGIN: ["Inicio de sesión", "a-green"], LOGIN_FALLIDO: ["Acceso denegado", "a-red"],
} as Record<AccionAuditoria, [string, string]>;
const RANGOS = [{ v: "1", t: "Últimas 24 horas" }, { v: "7", t: "Últimos 7 días" }, { v: "30", t: "Últimos 30 días" }, { v: "90", t: "Últimos 90 días" }, { v: "", t: "Todo el historial" }];
const VACIO = { usuario: "", accion: "", modulo: "", rango: "7" };

const modulo = (m: string) => MODULOS[m] ?? m.charAt(0).toUpperCase() + m.slice(1);
const valor = (v: unknown) => (v === null || v === undefined || v === "" ? "—" : typeof v === "object" ? JSON.stringify(v) : String(v));
function resumen(d?: Record<string, unknown> | null) {
  if (!d || !Object.keys(d).length) return null;
  return Object.entries(d).slice(0, 4).map(([k, v]) => `${k.replace(/_/g, " ")}: ${valor(v)}`).join(", ");
}

/** UC-23 Bitácora de auditoría del sistema (registro inalterable). */
export function AuditoriaPage() {
  const [tab, setTab] = useState<"operaciones" | "seguridad">("operaciones");
  const usuarios = useUsuarios({ page_size: 200 }).data?.items ?? [];
  const modulos = useModulosAuditoria().data ?? [];
  const [form, setForm] = useState(VACIO);
  const [f, setF] = useState(VACIO);
  const [page, setPage] = useState(1);
  // Se fija al consultar (no en cada render) para que la clave de la consulta sea estable
  const desde = useMemo(() => (f.rango ? new Date(Date.now() - Number(f.rango) * 86_400_000).toISOString().slice(0, 16) : undefined), [f]);
  const { data, isLoading, error } = useAuditoria({
    categoria: tab, usuario_id: f.usuario ? Number(f.usuario) : undefined, accion: (f.accion || undefined) as AccionAuditoria | undefined,
    modulo: f.modulo || undefined, desde, page, page_size: 25,
  });
  const consultar = (e: FormEvent) => { e.preventDefault(); setF(form); setPage(1); };
  const cambiarTab = (t: typeof tab) => { setTab(t); setPage(1); };

  return (
    <>
      <PageHeader ruta="Gerencia / Control interno y seguridad" titulo="Bitácora de Auditoría del Sistema"
        descripcion="Rastreo inalterable de modificaciones, anulaciones, accesos y cierres contables" salir="corto" />
      <div className="page-body">
        <form className="filter-card" onSubmit={consultar}>
          <div className="tabs tabs-big">
            <button type="button" className={`tab ${tab === "operaciones" ? "active" : ""}`} onClick={() => cambiarTab("operaciones")}>
              <span className="tab-ico"><Sheet /></span>Registro de Operaciones{tab === "operaciones" && <span className="tab-extra live-tag">Activa</span>}
            </button>
            <button type="button" className={`tab ${tab === "seguridad" ? "active" : ""}`} onClick={() => cambiarTab("seguridad")}>
              <span className="tab-ico"><UsersRound /></span>Seguridad e Intentos de Acceso<span className="tab-extra">{tab === "seguridad" ? <span className="live-tag">Activa</span> : "Flujo Alternativo A"}</span>
            </button>
          </div>
          <div className="filter-row">
            <div className="field">
              <label className="field-label" htmlFor="a-u">Nombre de Usuario</label>
              <select id="a-u" className="select" value={form.usuario} onChange={(e) => setForm({ ...form, usuario: e.target.value })}>
                <option value="">Todos los usuarios</option>
                {usuarios.map((u) => <option key={u.id} value={u.id}>{u.nombre_completo}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label" htmlFor="a-a">Tipo de Operación</label>
              <select id="a-a" className="select" value={form.accion} onChange={(e) => setForm({ ...form, accion: e.target.value })}>
                <option value="">Todas las operaciones</option>
                {Object.entries(ACCIONES).filter(([k]) => (tab === "seguridad") === k.startsWith("LOGIN")).map(([k, [t]]) => <option key={k} value={k}>{t}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label" htmlFor="a-m">Módulo afectado</label>
              <select id="a-m" className="select" value={form.modulo} onChange={(e) => setForm({ ...form, modulo: e.target.value })}>
                <option value="">Todos los módulos</option>
                {modulos.map((m) => <option key={m} value={m}>{modulo(m)}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label" htmlFor="a-r">Rango de Fechas/Horas</label>
              <select id="a-r" className="select" value={form.rango} onChange={(e) => setForm({ ...form, rango: e.target.value })}>
                {RANGOS.map((r) => <option key={r.v} value={r.v}>{r.t}</option>)}
              </select>
            </div>
            <button className="btn btn-primary">Consultar Bitácora</button>
          </div>
        </form>

        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><ReceiptText /></div>
              <div>
                <h2 className="card-title">{tab === "operaciones" ? "Logs Inalterables del Sistema" : "Eventos de Seguridad y Acceso"}</h2>
                <p className="card-sub">{tab === "operaciones" ? "Operaciones críticas y cierres contables" : "Inicios de sesión e intentos rechazados"}</p>
              </div>
            </div>
            <span className="live-pill">Trazabilidad protegida</span>
          </div>
          <div className="table-wrap">
            <table className="table table-xl">
              <thead>
                <tr><th>Fecha y hora exacta</th><th>Usuario</th><th>Rol</th><th>Dirección IP</th><th>Módulo</th><th>Acción realizada</th><th>Valores modificados (antes / después)</th></tr>
              </thead>
              <tbody>{data?.items.map((a) => <Fila key={a.id} a={a} />)}</tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando bitácora…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
            {data && data.items.length === 0 && (
              <div className="empty-state"><strong>No se registraron transacciones operativas ni de seguridad bajo los criterios especificados</strong>Modifique los filtros de búsqueda.</div>
            )}
          </div>
          <div className="card-footer">
            <span>
              Mostrando {data?.items.length ?? 0} de {data?.total ?? 0} registros inalterables
              {data && data.total > data.page_size && (
                <>
                  {" · "}
                  <button className="btn btn-soft" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>{" "}
                  <button className="btn btn-soft" disabled={page * data.page_size >= data.total} onClick={() => setPage(page + 1)}>Siguiente</button>
                </>
              )}
            </span>
            <span>Los eventos no pueden editarse ni eliminarse</span>
          </div>
        </section>
      </div>
    </>
  );
}

function Fila({ a }: { a: Auditoria }) {
  const d = new Date(a.fecha_hora);
  const [tipo, clase] = ACCIONES[a.accion] ?? [a.accion, "a-blue"];
  const fallido = a.accion === "LOGIN_FALLIDO";
  const nombre = a.usuario_nombre ?? a.username ?? "Desconocido";
  const antes = resumen(a.datos_antes as Record<string, unknown> | null);
  const despues = resumen(a.datos_despues as Record<string, unknown> | null);
  return (
    <tr>
      <td>
        <div className="cell-stack">
          <span className="small-strong">{d.toLocaleDateString("es-BO", { day: "2-digit", month: "2-digit", year: "numeric" })}</span>
          <span className="mono time">{d.toLocaleTimeString("es-BO", { hour12: false })}</span>
        </div>
      </td>
      <td><div className="person"><span className="avatar sm">{iniciales(nombre)}</span><span className="small-strong">{nombre}</span></div></td>
      <td>{a.rol ? <span className="pill pill-slate role-chip">{nombreRol(a.rol as never) ?? a.rol}</span> : "—"}</td>
      <td><span className="ip-chip mono">{a.ip ?? "—"}</span></td>
      <td><span className="mod-chip">{modulo(a.modulo)}</span></td>
      <td className="accion-cell">
        <small className={clase}>{tipo}</small>
        <strong>{a.descripcion ?? `${tipo} de ${a.entidad ?? "registro"}${a.entidad_id ? ` #${a.entidad_id}` : ""}`}</strong>
        <span className={`pill pill-sq ${fallido ? "pill-red" : "pill-green"} xs`}>{fallido ? "Fallido" : "Exitoso"}</span>
      </td>
      <td>
        <div className="diff-box">
          {antes || despues ? <>Antes: {antes ?? "Sin registro"} / Después: {despues ?? "—"}</> : <span className="cell-sub">Sin cambios de datos</span>}
        </div>
      </td>
    </tr>
  );
}
