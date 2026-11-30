import { useState } from "react";
import { Search, Truck, Wrench } from "lucide-react";
import type { AlertaMantenimiento, TipoComponente } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { Drawer } from "../components/ui/Drawer";
import { Kpi } from "../components/ui/Kpi";
import { useDebounce } from "../hooks/useDebounce";
import { useAlertasMantenimiento, useResumenAlertas } from "../hooks/useFlota";
import { etiqueta, formatFechaCorta, formatKm, formatNum } from "../utils/format";
import { IntervencionModal } from "./mantenimiento/IntervencionModal";

const SERVICIOS: { valor: TipoComponente | ""; texto: string }[] = [
  { valor: "", texto: "Todos" },
  { valor: "ACEITE_MOTOR", texto: "Cambio de aceite" },
  { valor: "FILTRO_ACEITE", texto: "Filtros" },
  { valor: "NEUMATICOS", texto: "Neumáticos" },
  { valor: "FRENOS", texto: "Frenos" },
  { valor: "SISTEMA_HIDRAULICO", texto: "Sistema Hidráulico" },
];

/** UC-19 Alertas de mantenimiento preventivo por kilometraje. */
export function AlertasMantenimientoPage() {
  const { puede } = useAuth();
  const [tipo, setTipo] = useState<TipoComponente | "">("");
  const [q, setQ] = useState("");
  const busqueda = useDebounce(q);
  const { data, isLoading, error } = useAlertasMantenimiento(tipo || undefined, busqueda || undefined);
  const r = useResumenAlertas().data;
  const [detalle, setDetalle] = useState<AlertaMantenimiento | null>(null);
  const [ot, setOt] = useState<number | null>(null);

  return (
    <>
      <PageHeader ruta="Administración / Mantenimiento preventivo" titulo="Alertas de Mantenimiento Preventivo"
        descripcion="Monitoreo de tractocamiones que superaron el umbral de kilometraje" />
      <div className="page-body">
        <div className="kpi-grid kpi-grid-3">
          <Kpi sinIcono tint="#fef2f2" label="Total alertas críticas (rojo)" valor={r?.criticas} sub="Requieren intervención inmediata" />
          <Kpi sinIcono tint="#fff7ed" label="Servicios próximos a vencer (ámbar)" valor={r?.proximas} sub="Dentro del margen preventivo" />
          <Kpi sinIcono tint="#f0fdf4" label="Unidades operativas seguras (verde)" valor={r?.seguras} sub="Sin ciclos de servicio pendientes" />
        </div>
        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><Wrench /></div>
              <div>
                <h2 className="card-title">Panel de alertas por kilometraje</h2>
                <p className="card-sub">Actualización automática según lectura de odómetro</p>
              </div>
            </div>
            <div className="card-tools tools-labeled">
              <div className="field">
                <label className="field-label" htmlFor="f-serv">Filtrar por Tipo de Servicio</label>
                <select id="f-serv" className="select select-wide" value={tipo} onChange={(e) => setTipo(e.target.value as TipoComponente | "")}>
                  {SERVICIOS.map((s) => <option key={s.valor} value={s.valor}>{s.texto}</option>)}
                </select>
              </div>
              <div className="search-wrap">
                <Search />
                <input className="input search search-md" placeholder="Buscar por placa..." value={q} onChange={(e) => setQ(e.target.value)} />
              </div>
            </div>
          </div>
          <div className="table-wrap">
            <table className="table table-lg">
              <thead>
                <tr><th>Nro. de placa</th><th>Marca / modelo</th><th>Kilometraje actual</th><th>Límite de servicio (umbral)</th>
                  <th>Tipo de servicio recomendado</th><th>Nivel de alerta</th><th>Acciones</th></tr>
              </thead>
              <tbody>
                {data?.map((a) => (
                  <tr key={a.vehiculo_id}>
                    <td><span className="chip-placa">{a.placa}</span></td>
                    <td>
                      <div className="cell-stack">
                        <span className="strong">{[a.marca, a.modelo].filter(Boolean).join(" ") || "—"}</span>
                        <span className="cell-sub">{etiqueta(a.tipo_vehiculo)}{a.anio ? ` · ${a.anio}` : ""}</span>
                      </div>
                    </td>
                    <td>
                      <div className="cell-stack">
                        <span className="strong">{formatKm(a.odometro_actual)}</span>
                        <span className="km-diff">{a.km_diferencia >= 0 ? `+${formatNum(a.km_diferencia)} Km excedidos` : `${formatNum(-a.km_diferencia)} Km restantes`}</span>
                      </div>
                    </td>
                    <td className="medium">{formatKm(a.km_umbral)}</td>
                    <td><span className="service-tag">{a.servicio_recomendado}</span></td>
                    <td>
                      <span className={`pill pill-dot ${a.nivel === "VENCIDO" ? "pill-red" : "pill-amber"}`}>
                        {a.nivel === "VENCIDO" ? "Mantenimiento Requerido" : "Próximo"}
                      </span>
                    </td>
                    <td><button className="btn btn-primary btn-sm" onClick={() => setDetalle(a)}>Ver Detalle</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando alertas…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
            {data && data.length === 0 && (
              tipo || busqueda
                ? <div className="empty-state"><strong>Sin alertas para el filtro aplicado</strong>Ninguna unidad tiene ese tipo de servicio vencido o próximo.</div>
                : <div className="empty-state"><strong>Todas las unidades de la flota se encuentran operativas y sin alertas de mantenimiento pendientes</strong>Ninguna unidad tiene ciclos de servicio vencidos o próximos.</div>
            )}
          </div>
          <div className="card-footer">
            <span>Mostrando {data?.length ?? 0} de {data?.length ?? 0} alertas</span>
            <span>Las unidades con ciclo cumplido quedan bloqueadas para nuevos despachos</span>
          </div>
        </section>
      </div>

      <Drawer abierto={!!detalle} onCerrar={() => setDetalle(null)} eyebrow="Diagnóstico técnico" titulo="Detalle de mantenimiento"
        subtitulo={detalle ? `${detalle.placa} · ${[detalle.marca, detalle.modelo].filter(Boolean).join(" ")}` : undefined}
        pie={
          <>
            <button className="btn btn-outline" onClick={() => setDetalle(null)}>Cerrar Detalle</button>
            {puede(P.MANT) && detalle && (
              <button className="btn btn-primary" onClick={() => { setOt(detalle.vehiculo_id); setDetalle(null); }}>Crear Orden de Mantenimiento</button>
            )}
          </>
        }>
        {detalle && (
          <>
            <div className="ficha-box">
              <div className="icon-tile"><Truck /></div>
              <div>
                <small>Ficha técnica del vehículo</small>
                <strong>{[detalle.marca, detalle.modelo].filter(Boolean).join(" ")}{detalle.anio ? ` · Año ${detalle.anio}` : ""}</strong>
                <span>{etiqueta(detalle.tipo_vehiculo)} de carga pesada · Placa {detalle.placa}</span>
              </div>
            </div>
            <div className="grid-2 tight">
              <div className="data-tile"><small>Kilometraje actual</small><strong>{formatKm(detalle.odometro_actual)}</strong></div>
              <div className="data-tile"><small>Umbral programado</small><strong>{formatKm(detalle.km_umbral)}</strong></div>
              <div className="data-tile"><small>Servicio recomendado</small><strong>{detalle.servicio_recomendado}</strong></div>
              <div className="data-tile"><small>Último servicio</small><strong>
                {detalle.ultimo_servicio ? `${formatFechaCorta(detalle.ultimo_servicio.fecha)} · ${formatKm(detalle.ultimo_servicio.odometro)}` : "Sin registro"}
              </strong></div>
            </div>
            <div className="comp-list">
              <div className="comp-head"><strong>Componentes con ciclo cumplido</strong><span>{detalle.componentes.length} componentes</span></div>
              {detalle.componentes.map((c, i) => (
                <div key={c.componente_id} className="comp-row">
                  <span className={`comp-num ${c.nivel === "VENCIDO" ? "" : "amber"}`}>{String(i + 1).padStart(2, "0")}</span>
                  <div><strong>{c.componente}</strong><small>Uso {formatNum(c.km_uso)} de {formatNum(c.intervalo_km)} Km · revisión o sustitución según plan preventivo</small></div>
                  <span className={`pill pill-sq ${c.nivel === "VENCIDO" ? "pill-red" : "pill-amber"}`}>{c.nivel === "VENCIDO" ? "Vencido" : "Próximo"}</span>
                </div>
              ))}
            </div>
            <div className="rule-box rule-red">
              <strong>Regla de negocio</strong>
              La unidad debe ingresar a mantenimiento y quedar bloqueada para nuevos despachos cuando alcance el kilometraje límite.
            </div>
          </>
        )}
      </Drawer>
      <IntervencionModal abierto={ot !== null} vehiculoId={ot ?? undefined} onCerrar={() => setOt(null)} />
    </>
  );
}
