import { useState } from "react";
import { Wrench } from "lucide-react";
import { mantenimientoApi } from "../api/endpoints";
import { PageHeader } from "../components/PageHeader";
import { DonutChart } from "../components/charts/DonutChart";
import { useCostosMantenimiento, useOrdenesTrabajo, useVehiculos } from "../hooks/useFlota";
import { formatDec, hoyISO, sumarDias } from "../utils/format";
import { OrdenesTabla } from "./OrdenesTallerPage";

const RANGOS = [
  { valor: "3", texto: "Últimos 3 meses" },
  { valor: "6", texto: "Últimos 6 meses" },
  { valor: "12", texto: "Últimos 12 meses" },
  { valor: "anio", texto: "Año en curso" },
];
function rango(v: string) {
  const hasta = hoyISO();
  const desde = v === "anio" ? `${hasta.slice(0, 4)}-01-01` : sumarDias(hasta, -Math.round(Number(v) * 30.44));
  return { desde, hasta };
}

/** UC-21 Costo acumulado de mantenimiento por unidad (fuente: órdenes cerradas de UC-20). */
export function CostosMantenimientoPage() {
  const vehiculos = useVehiculos({ page_size: 200 }).data?.items.filter((v) => v.tipo !== "SEMIRREMOLQUE") ?? [];
  const [form, setForm] = useState({ vehiculo: "", rango: "12" });
  const [params, setParams] = useState<{ vehiculo: string; rango: string } | null>(null);
  const activo = params ?? (vehiculos[0] ? { vehiculo: String(vehiculos[0].id), rango: "12" } : null);
  const r = activo ? rango(activo.rango) : null;
  const vid = activo ? Number(activo.vehiculo) : undefined;
  const costos = useCostosMantenimiento({ vehiculo_id: vid, desde: r?.desde, hasta: r?.hasta });
  const ordenes = useOrdenesTrabajo({ vehiculo_id: vid, estado: "CERRADA", fecha_desde: r?.desde, fecha_hasta: r?.hasta, page_size: 100 });
  const c = costos.data?.[0];
  const placa = vehiculos.find((v) => v.id === vid)?.placa ?? "";
  const textoRango = RANGOS.find((x) => x.valor === activo?.rango)?.texto ?? "";
  const pct = (x?: number) => (c && c.costo_total ? Math.round(((x ?? 0) / c.costo_total) * 100) : 0);
  const sinDatos = costos.data && !c;

  return (
    <>
      <PageHeader ruta="Contabilidad / Costos de mantenimiento" titulo="Costo Acumulado de Mantenimiento por Unidad"
        descripcion="Consolidación financiera de repuestos, insumos y mano de obra de taller" salir="corto" accionesAlFinal
        acciones={<button className="btn btn-light" disabled={!activo} onClick={() => r && mantenimientoApi.exportarCostos("pdf", { vehiculo_id: vid, desde: r.desde, hasta: r.hasta })}>Exportar Resumen a PDF/Excel</button>} />
      <div className="page-body">
        <form className="filter-card params-card" onSubmit={(e) => { e.preventDefault(); setParams({ vehiculo: form.vehiculo || String(vehiculos[0]?.id ?? ""), rango: form.rango }); }}>
          <div className="params-title"><small>Parámetros de cálculo financiero</small><strong>Seleccione la unidad y el periodo contable</strong></div>
          <div className="field">
            <label className="field-label" htmlFor="c-veh">Placa del Vehículo</label>
            <select id="c-veh" className="select" value={form.vehiculo || activo?.vehiculo || ""} onChange={(e) => setForm({ ...form, vehiculo: e.target.value })}>
              {vehiculos.map((v) => <option key={v.id} value={v.id}>{v.placa}</option>)}
            </select>
          </div>
          <div className="field">
            <label className="field-label" htmlFor="c-rango">Rango de Fechas a analizar</label>
            <select id="c-rango" className="select" value={form.rango} onChange={(e) => setForm({ ...form, rango: e.target.value })}>
              {RANGOS.map((x) => <option key={x.valor} value={x.valor}>{x.texto}</option>)}
            </select>
          </div>
          <button className="btn btn-primary">Ejecutar Cálculo</button>
        </form>

        <div className="kpi-grid costos-kpis">
          <div className="kpi kpi-center"><div className="kpi-body"><div className="kpi-label">Costo total acumulado (Bs.)</div>
            <div className="kpi-value">{formatDec(c?.costo_total ?? 0)}</div><div className="kpi-sub">{placa} · {textoRango}</div></div></div>
          <div className="kpi kpi-center"><div className="kpi-body"><div className="kpi-label">Inversión en repuestos (Bs.)</div>
            <div className="kpi-value">{formatDec(c?.costo_repuestos ?? 0)}</div><div className="kpi-sub">{pct(c?.costo_repuestos)}% del costo acumulado</div></div></div>
          <div className="kpi kpi-center"><div className="kpi-body"><div className="kpi-label">Gasto en mano de obra (Bs.)</div>
            <div className="kpi-value">{formatDec(c?.costo_mano_obra ?? 0)}</div><div className="kpi-sub">{pct(c?.costo_mano_obra)}% del costo acumulado</div></div></div>
          <div className="kpi kpi-donut">
            <div className="kpi-body">
              <small className="eyebrow">Distribución por tipo</small>
              <strong>Preventivo vs. Correctivo</strong>
              <DonutChart tam={112} grosor={16} centro={`${pct(c?.costo_preventivo)}%`} sub="Preventivo"
                datos={[{ etiqueta: "Preventivo", valor: c?.costo_preventivo ?? 0, color: "#2563eb" }, { etiqueta: "Correctivo", valor: c?.costo_correctivo ?? 0, color: "#e2e8f0" }]} />
              <div className="mini-legend">
                <span><i style={{ background: "#2563eb" }} />Preventivo<small>{pct(c?.costo_preventivo)}%</small></span>
                <span><i style={{ background: "#e2e8f0" }} />Correctivo<small>{pct(c?.costo_correctivo)}%</small></span>
              </div>
            </div>
          </div>
        </div>

        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><Wrench /></div>
              <div>
                <h2 className="card-title">Detalle de Órdenes de Trabajo</h2>
                <p className="card-sub">{placa} · {textoRango}</p>
              </div>
            </div>
            <span className="badge-count">{ordenes.data?.total ?? 0} intervenciones consolidadas</span>
          </div>
          {sinDatos ? (
            <div className="empty-state"><strong>El vehículo no registra intervenciones mecánicas ni costos acumulados en el periodo especificado</strong>
              {placa} no registra órdenes de trabajo cerradas en {textoRango.toLowerCase()}.</div>
          ) : <OrdenesTabla items={ordenes.data?.items} detalle />}
          <div className="card-footer">
            <span>Fuente: Órdenes de Trabajo y Mantenimiento</span>
            <span>Consolidación por placa y periodo seleccionado</span>
          </div>
        </section>
      </div>
    </>
  );
}
