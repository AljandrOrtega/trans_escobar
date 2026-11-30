import { useState, type FormEvent } from "react";
import { ArrowRight, Search, Sheet } from "lucide-react";
import { viajesApi, type FiltrosViajes } from "../api/endpoints";
import type { EstadoViaje } from "../api/types";
import { PageHeader } from "../components/PageHeader";
import { EstadoViajePill, iniciales } from "../components/ui/Pills";
import { useToast } from "../components/ui/Toast";
import { useClientes, useProductos } from "../hooks/useComercial";
import { useViajes } from "../hooks/useViajes";
import { formatDec, formatFechaCorta, hoyISO, sumarDias } from "../utils/format";

const ESTADOS: { valor: EstadoViaje | ""; texto: string }[] = [
  { valor: "", texto: "Todos" }, { valor: "PROGRAMADO", texto: "Programado" }, { valor: "EN_TRANSITO", texto: "En tránsito" },
  { valor: "CARGA_ENTREGADA", texto: "En destino" }, { valor: "COMPLETADO", texto: "Completado" },
  { valor: "LIQUIDADO", texto: "Liquidado" }, { valor: "ANULADO", texto: "Anulado" },
];
const RANGOS = [
  { valor: "", texto: "Todas las fechas" }, { valor: "7", texto: "Últimos 7 días" }, { valor: "30", texto: "Últimos 30 días" },
  { valor: "90", texto: "Últimos 90 días" }, { valor: "365", texto: "Último año" },
];
const VACIO = { buscar: "", estado: "", cliente: "", producto: "", origen: "", destino: "", rango: "" };

/** UC-10 Planilla general de viajes operados + UC-11 búsqueda y filtrado avanzado. */
export function PlanillaViajesPage() {
  const toast = useToast();
  const clientes = useClientes({ page_size: 200 }).data?.items ?? [];
  const productos = useProductos().data ?? [];
  const [form, setForm] = useState(VACIO);
  const [aplicado, setAplicado] = useState(VACIO);
  const [page, setPage] = useState(1);
  const filtros: FiltrosViajes = {
    buscar: aplicado.buscar.trim() || undefined,
    estado: aplicado.estado ? [aplicado.estado as EstadoViaje] : undefined,
    cliente_id: aplicado.cliente ? Number(aplicado.cliente) : undefined,
    producto_id: aplicado.producto ? Number(aplicado.producto) : undefined,
    origen: aplicado.origen.trim() || undefined,
    destino: aplicado.destino.trim() || undefined,
    fecha_desde: aplicado.rango ? sumarDias(hoyISO(), -Number(aplicado.rango)) : undefined,
  };
  const hayFiltros = Object.values(aplicado).some((v) => v.trim() !== "");
  const { data, isLoading, error } = useViajes({ ...filtros, page, page_size: 25 });

  function aplicar(e: FormEvent) {
    e.preventDefault();
    setAplicado(form);
    setPage(1);
  }
  async function exportar() {
    try {
      const { buscar, estado, cliente_id, producto_id, origen, destino, fecha_desde } = filtros;
      await viajesApi.exportar("xlsx", { buscar, estado, cliente_id, producto_id, origen, destino, fecha_desde });
    } catch (err) {
      toast((err as Error).message, "error");
    }
  }

  return (
    <>
      <PageHeader ruta="Operaciones / Reportes consolidados" titulo="Planilla General de Viajes Operados"
        descripcion="Seguimiento consolidado del estado operativo, fechas y asignaciones de la flota" salir="corto"
        acciones={<button className="btn btn-primary" onClick={exportar}>Exportar Reporte</button>} />
      <div className="page-body">
        <form className="filter-card" onSubmit={aplicar}>
          <div className="filter-head">
            <div className="card-title-group">
              <Search className="filter-ico" />
              <div>
                <h2 className="card-title sm">Búsqueda y filtrado avanzado de viajes</h2>
                <p className="card-sub">Combine criterios operativos, comerciales y fechas de despacho para filtrar la planilla</p>
              </div>
            </div>
            <span className="badge-gray">{data?.total ?? 0} registros visibles</span>
          </div>
          <div className="filter-row">
            <div className="field field-grow">
              <label className="field-label" htmlFor="pv-q">Placa de camión o chofer</label>
              <input id="pv-q" className="input" placeholder="Buscar por placa de camión o chofer..." value={form.buscar}
                onChange={(e) => setForm({ ...form, buscar: e.target.value })} />
            </div>
            <div className="field">
              <label className="field-label" htmlFor="pv-e">Estado operativo</label>
              <select id="pv-e" className="select" value={form.estado} onChange={(e) => setForm({ ...form, estado: e.target.value })}>
                {ESTADOS.map((s) => <option key={s.valor} value={s.valor}>{s.texto}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label" htmlFor="pv-c">Cliente Corporativo</label>
              <select id="pv-c" className="select" value={form.cliente} onChange={(e) => setForm({ ...form, cliente: e.target.value })}>
                <option value="">Todos</option>
                {clientes.map((c) => <option key={c.id} value={c.id}>{c.razon_social}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label" htmlFor="pv-r">Rango de fechas de despacho</label>
              <select id="pv-r" className="select" value={form.rango} onChange={(e) => setForm({ ...form, rango: e.target.value })}>
                {RANGOS.map((s) => <option key={s.valor} value={s.valor}>{s.texto}</option>)}
              </select>
            </div>
          </div>
          <div className="filter-row filter-row-2">
            <div className="field">
              <label className="field-label" htmlFor="pv-p">Tipo de grano / producto</label>
              <select id="pv-p" className="select" value={form.producto} onChange={(e) => setForm({ ...form, producto: e.target.value })}>
                <option value="">Todos</option>
                {productos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label" htmlFor="pv-o">Origen</label>
              <input id="pv-o" className="input" placeholder="Ej. Cuatro Cañadas" value={form.origen}
                onChange={(e) => setForm({ ...form, origen: e.target.value })} />
            </div>
            <div className="field">
              <label className="field-label" htmlFor="pv-d">Destino</label>
              <input id="pv-d" className="input" placeholder="Ej. Puerto Quijarro" value={form.destino}
                onChange={(e) => setForm({ ...form, destino: e.target.value })} />
            </div>
            <button className="btn btn-primary">Aplicar Filtros</button>
            <button type="button" className="btn btn-gray" onClick={() => { setForm(VACIO); setAplicado(VACIO); setPage(1); }}>Restablecer Filtros</button>
          </div>
        </form>

        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><Sheet /></div>
              <div>
                <h2 className="card-title">Viajes Operados</h2>
                <p className="card-sub">Planilla consolidada de operaciones y liquidaciones</p>
              </div>
            </div>
            <span className="total-tn">Total transportado: <strong>{formatDec(data?.toneladas_total ?? 0)} Tn</strong></span>
          </div>
          <div className="table-wrap">
            <table className="table table-lg">
              <thead>
                <tr><th>Código de viaje</th><th>Cliente corporativo</th><th>Placa de camión</th><th>Chofer asignado</th>
                  <th>Ruta (origen - destino)</th><th>Estado operativo</th><th>Toneladas netas</th><th>Fecha</th></tr>
              </thead>
              <tbody>
                {data?.items.map((v) => (
                  <tr key={v.id}>
                    <td><span className="chip-code">{v.codigo}</span></td>
                    <td className="strong small-strong">{v.cliente_razon_social}</td>
                    <td><span className="chip-placa">{v.tractocamion_placa}</span></td>
                    <td><div className="person"><span className="avatar sm">{iniciales(v.conductor_nombre)}</span><span className="small-strong">{v.conductor_nombre}</span></div></td>
                    <td><span className="route-inline">{v.origen}<ArrowRight />{v.destino}</span></td>
                    <td><EstadoViajePill estado={v.estado} /></td>
                    <td className={v.toneladas_netas != null ? "strong small-strong" : "cell-sub"}>{v.toneladas_netas != null ? `${formatDec(v.toneladas_netas)} Tn` : "Pendiente"}</td>
                    <td><div className="cell-stack"><span className="cell-sub up">Salida</span><span className="small-text">{formatFechaCorta(v.fecha_salida_programada)}</span></div></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando viajes…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
            {data && data.items.length === 0 && (
              hayFiltros
                ? <div className="empty-state"><strong>No se encontraron registros con los criterios de búsqueda seleccionados</strong>Modifique los parámetros de búsqueda o restablezca los filtros.</div>
                : <div className="empty-state"><strong>No se encontraron viajes operados en la vista actual</strong>Los viajes aparecerán aquí cuando se programen despachos.</div>
            )}
          </div>
          <div className="card-footer">
            <span>
              Mostrando {data?.items.length ?? 0} de {data?.total ?? 0} viajes operados
              {data && data.total > data.page_size && (
                <>
                  {" · "}
                  <button className="btn btn-soft" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>{" "}
                  <button className="btn btn-soft" disabled={page * data.page_size >= data.total} onClick={() => setPage(page + 1)}>Siguiente</button>
                </>
              )}
            </span>
            <span>Filtros combinables por operación, recurso, ruta y cliente</span>
          </div>
        </section>
      </div>
    </>
  );
}
