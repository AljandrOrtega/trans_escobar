import { useState, type FormEvent } from "react";
import { reportesApi, type FiltrosRentabilidad } from "../api/endpoints";
import { PageHeader } from "../components/PageHeader";
import { BarChart } from "../components/charts/BarChart";
import { DonutChart, Leyenda } from "../components/charts/DonutChart";
import { useToast } from "../components/ui/Toast";
import { useClientes } from "../hooks/useComercial";
import { useVehiculos } from "../hooks/useFlota";
import { useConsolidado, useRentabilidadClientes, useRentabilidadUnidades } from "../hooks/useReportes";
import { formatDec, formatMontoEntero, formatNum, hoyISO, sumarDias } from "../utils/format";

const RANGOS = [
  { valor: "mes", texto: "Mes en curso" }, { valor: "3", texto: "Últimos 3 meses" },
  { valor: "6", texto: "Últimos 6 meses" }, { valor: "12", texto: "Últimos 12 meses" },
];
function rango(v: string) {
  const hasta = hoyISO();
  return { desde: v === "mes" ? `${hasta.slice(0, 8)}01` : sumarDias(hasta, -Math.round(Number(v) * 30.44)), hasta };
}

/** UC-22 Dashboard ejecutivo de rentabilidad. */
export function DashboardPage() {
  const toast = useToast();
  const [tab, setTab] = useState<"global" | "clientes">("global");
  const clientes = useClientes({ page_size: 200 }).data?.items ?? [];
  const tractos = useVehiculos({ tipo: "TRACTOCAMION", page_size: 200 }).data?.items ?? [];
  const [form, setForm] = useState({ rango: "6", cliente: "", vehiculo: "" });
  const [f, setF] = useState(form);
  const filtros: FiltrosRentabilidad = { ...rango(f.rango), cliente_id: f.cliente ? Number(f.cliente) : undefined,
    vehiculo_id: f.vehiculo ? Number(f.vehiculo) : undefined };
  const k = useConsolidado(filtros).data;
  // Solo unidades motorizadas: el gráfico compara la ganancia por tractocamión
  const unidades = (useRentabilidadUnidades(filtros).data ?? []).filter((u) => tractos.some((t) => t.id === u.vehiculo_id));
  const porCliente = useRentabilidadClientes(rango(f.rango)).data ?? [];
  const [exportando, setExportando] = useState(false);

  const generar = (e: FormEvent) => { e.preventDefault(); setF(form); };
  async function pdf() {
    setExportando(true);
    try { await reportesApi.ejecutivoPdf(filtros); } catch (err) { toast((err as Error).message, "error"); } finally { setExportando(false); }
  }

  const costos = k ? [
    { etiqueta: "Ruta y diésel", valor: k.gastos_ruta, color: "#2563eb" },
    { etiqueta: "Sueldos", valor: k.costo_personal, color: "#f59e0b" },
    { etiqueta: "Mantenimiento", valor: k.mantenimiento, color: "#a855f7" },
  ] : [];
  const pctIngresos = (x?: number) => (k && k.ingresos ? Math.round(((x ?? 0) / k.ingresos) * 100) : 0);
  const sinDatos = k && k.viajes_liquidados === 0 && k.egresos === 0;

  return (
    <>
      <PageHeader ruta="Gerencia / Inteligencia financiera" titulo="Dashboard Ejecutivo de Rentabilidad"
        descripcion="Análisis de utilidad neta consolidando ingresos brutos y deduciendo costos operativos, sueldos y mantenimiento"
        salir="corto" accionesAlFinal acciones={<button className="btn btn-primary" onClick={pdf} disabled={exportando}>{exportando ? "Generando…" : "Exportar Reporte PDF"}</button>} />
      <div className="page-body">
        <form className="filter-card" onSubmit={generar}>
          <div className="tabs">
            <button type="button" className={`tab ${tab === "global" ? "active" : ""}`} onClick={() => setTab("global")}>Consolidado Global</button>
            <button type="button" className={`tab ${tab === "clientes" ? "active" : ""}`} onClick={() => setTab("clientes")}>Rentabilidad por Cliente</button>
          </div>
          <div className="filter-row">
            <div className="field">
              <label className="field-label" htmlFor="d-r">Rango de Fechas</label>
              <select id="d-r" className="select" value={form.rango} onChange={(e) => setForm({ ...form, rango: e.target.value })}>
                {RANGOS.map((r) => <option key={r.valor} value={r.valor}>{r.texto}</option>)}
              </select>
            </div>
            <div className="field field-grow">
              <label className="field-label" htmlFor="d-c">Cliente Corporativo</label>
              <select id="d-c" className="select" value={form.cliente} onChange={(e) => setForm({ ...form, cliente: e.target.value })}>
                <option value="">Todos los clientes</option>
                {clientes.map((c) => <option key={c.id} value={c.id}>{c.razon_social}</option>)}
              </select>
            </div>
            <div className="field field-grow">
              <label className="field-label" htmlFor="d-v">Placa de Tractocamión</label>
              <select id="d-v" className="select" value={form.vehiculo} onChange={(e) => setForm({ ...form, vehiculo: e.target.value })}>
                <option value="">Toda la flota</option>
                {tractos.map((v) => <option key={v.id} value={v.id}>{v.placa}</option>)}
              </select>
            </div>
            <button className="btn btn-primary">Generar Reporte</button>
          </div>
        </form>

        {sinDatos ? (
          <div className="card empty-state"><strong>No existen datos financieros suficientes para procesar el reporte en el rango de fechas seleccionado</strong>
            No hay viajes liquidados ni costos registrados para los filtros seleccionados.</div>
        ) : tab === "global" ? (
          <>
            <div className="kpi-grid">
              <div className="kpi kpi-center sm"><div className="kpi-body"><div className="kpi-label">Ingresos brutos por fletes</div>
                <div className="kpi-value">{k ? formatMontoEntero(k.ingresos, "Bs.") : "–"}</div><div className="kpi-sub">{k?.viajes_liquidados ?? 0} operaciones consolidadas</div></div></div>
              <div className="kpi kpi-center sm" style={{ ["--kpi-tint" as string]: "#fffbeb" }}><div className="kpi-body"><div className="kpi-label">Gastos de ruta y diésel</div>
                <div className="kpi-value">{k ? formatMontoEntero(k.gastos_ruta, "Bs.") : "–"}</div><div className="kpi-sub">{pctIngresos(k?.gastos_ruta)}% de los ingresos</div></div></div>
              <div className="kpi kpi-center sm"><div className="kpi-body"><div className="kpi-label">Sueldos y mantenimiento</div>
                <div className="kpi-value">{k ? formatMontoEntero(k.costo_personal + k.mantenimiento, "Bs.") : "–"}</div><div className="kpi-sub">Costos laborales y técnicos</div></div></div>
              <div className={`kpi kpi-center sm ${k && k.utilidad_neta < 0 ? "kpi-loss" : "kpi-profit"}`}><div className="kpi-body"><div className="kpi-label">Utilidad neta real</div>
                <div className="kpi-value">{k ? formatMontoEntero(k.utilidad_neta, "Bs.") : "–"}</div><div className="kpi-sub strong-sub">Margen de rentabilidad: {k ? formatNum(Math.round(k.margen_porcentaje)) : 0}%</div></div></div>
            </div>
            <div className="dash-grid">
              <section className="card chart-card">
                <div className="chart-head"><div><small className="eyebrow">Comparativa de flota</small><h3>Ganancia Neta por Tractocamión</h3></div><span>Valores en Bs.</span></div>
                {unidades.length ? <BarChart datos={unidades.map((u) => ({ etiqueta: u.placa, valor: u.utilidad }))} alto={250} />
                  : <div className="table-empty">Sin viajes liquidados para la flota seleccionada.</div>}
              </section>
              <section className="card chart-card">
                <div className="chart-head"><div><small className="eyebrow">Composición consolidada</small><h3>Estructura de Costos Operativos</h3></div><span>{k ? formatMontoEntero(k.egresos, "Bs.") : ""}</span></div>
                <div className="donut-wrap"><DonutChart datos={costos} centro="100%" sub="Costos" tam={190} grosor={26} /></div>
                <Leyenda datos={costos} />
              </section>
            </div>
          </>
        ) : (
          <section className="card">
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Cliente</th><th>Viajes</th><th>Toneladas</th><th>Ingreso</th><th>Gastos de ruta</th><th>Comisiones</th><th>Utilidad</th><th>Margen</th></tr></thead>
                <tbody>
                  {porCliente.map((c, i) => (
                    <tr key={c.cliente}>
                      <td className="strong">{i < 3 && c.utilidad > 0 && <span className="rank">{i + 1}</span>}{c.cliente}</td>
                      <td>{c.viajes}</td><td>{formatDec(c.toneladas)} Tn</td><td className="medium">{formatMontoEntero(c.ingreso, "Bs.")}</td>
                      <td>{formatMontoEntero(c.gastos, "Bs.")}</td><td>{formatMontoEntero(c.comision, "Bs.")}</td>
                      <td className={c.utilidad >= 0 ? "txt-green" : "txt-red"}>{formatMontoEntero(c.utilidad, "Bs.")}</td>
                      <td><span className={`pill ${c.margen_porcentaje >= 0 ? "pill-green" : "pill-red"}`}>{formatDec(c.margen_porcentaje)} %</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {porCliente.length === 0 && <div className="table-empty">Sin viajes liquidados en el periodo.</div>}
            </div>
            <div className="card-footer"><span>Ordenado de mayor a menor utilidad</span><span>Identificación de clientes más rentables</span></div>
          </section>
        )}
      </div>
    </>
  );
}
