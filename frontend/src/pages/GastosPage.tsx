import { useState, type FormEvent } from "react";
import { Settings, Wallet } from "lucide-react";
import { ApiError } from "../api/client";
import type { CategoriaGasto, Gasto, Moneda } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { ConfirmModal } from "../components/ui/ConfirmModal";
import { Kpi } from "../components/ui/Kpi";
import { useToast } from "../components/ui/Toast";
import { useTipoCambioVigente } from "../hooks/useComercial";
import { useCrearGasto, useEliminarGasto, useGastos, useResumenGastos } from "../hooks/useFinanzas";
import { useVehiculos } from "../hooks/useFlota";
import { useViajes } from "../hooks/useViajes";
import { formatDec, formatFechaCorta, formatMonto, hoyISO } from "../utils/format";
import { DivisaModal } from "./gastos/DivisaModal";
import { EditarGastoModal } from "./gastos/EditarGastoModal";

export const CONCEPTOS: { valor: CategoriaGasto; texto: string; clase: string }[] = [
  { valor: "COMBUSTIBLE", texto: "Diésel", clase: "pill-amber" },
  { valor: "PEAJES", texto: "Peaje", clase: "pill-blue" },
  { valor: "VIATICOS_ADICIONALES", texto: "Viáticos", clase: "pill-purple" },
  { valor: "ALIMENTACION", texto: "Alimentación", clase: "pill-teal" },
  { valor: "EMERGENCIA_RUTA", texto: "Emergencia de ruta", clase: "pill-red" },
  { valor: "OTRO", texto: "Otro", clase: "pill-slate" },
];
const concepto = (c: CategoriaGasto) => CONCEPTOS.find((x) => x.valor === c) ?? CONCEPTOS[5];
const ESTADO_GASTO: Record<string, [string, string]> = {
  CONCILIADO: ["pill-green", "Conciliado"], VERIFICADO: ["pill-purple", "Verificado"], REGISTRADO: ["pill-blue", "Registrado"],
};

/** UC-13 tipo de cambio + UC-14 gastos de ruta y costos operativos. */
export function GastosPage() {
  const { puede } = useAuth();
  const toast = useToast();
  const [page, setPage] = useState(1);
  // Filtros del historial por fecha, camión y viaje (UC-14 paso 2)
  const [filtro, setFiltro] = useState({ desde: "", hasta: "", vehiculo: "", viaje: "" });
  const { data, isLoading, error: errLista } = useGastos({
    page, page_size: 25,
    fecha_desde: filtro.desde || undefined, fecha_hasta: filtro.hasta || undefined,
    vehiculo_id: filtro.vehiculo ? Number(filtro.vehiculo) : undefined, viaje_id: filtro.viaje ? Number(filtro.viaje) : undefined,
  });
  const r = useResumenGastos().data;
  const tc = useTipoCambioVigente("USD").data;
  const viajes = useViajes({ estado: ["PROGRAMADO", "EN_TRANSITO", "CARGA_ENTREGADA", "COMPLETADO"], page_size: 200 }).data?.items ?? [];
  const todosViajes = useViajes({ page_size: 200 }).data?.items ?? [];
  const camiones = (useVehiculos({ page_size: 200 }).data?.items ?? []).filter((v) => v.tipo !== "SEMIRREMOLQUE");
  const crear = useCrearGasto();
  const VACIO = { vincular: "viaje" as "viaje" | "camion", viaje: "", vehiculo: "", categoria: "COMBUSTIBLE" as CategoriaGasto,
    monto: "", moneda: "BOB" as Moneda, fecha: hoyISO(), comprobante: "", descripcion: "" };
  const [f, setF] = useState(VACIO);
  const [error, setError] = useState<ApiError | null>(null);
  const [divisa, setDivisa] = useState(false);
  const [editar, setEditar] = useState<Gasto | null>(null);
  const [eliminar, setEliminar] = useState<Gasto | null>(null);
  const eliminarGasto = useEliminarGasto();
  const editable = puede(P.GASTOS);
  const tcValor = tc?.valor ?? r?.tipo_cambio_usd;

  async function registrar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const porViaje = f.vincular === "viaje";
      const g = await crear.mutateAsync({
        viaje_id: porViaje ? Number(f.viaje) : null, vehiculo_id: porViaje ? null : Number(f.vehiculo),
        categoria: f.categoria, monto: Number(f.monto), moneda: f.moneda, fecha: f.fecha || null,
        numero_comprobante: f.comprobante.trim() || null, descripcion: f.descripcion.trim() || null,
        pagado_con_fondos: porViaje,
      });
      toast(`Gasto registrado: ${formatMonto(g.monto)}`);
      setF({ ...f, monto: "", comprobante: "", descripcion: "" });
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const pct = r && r.total ? Math.round((r.combustible / r.total) * 100) : 0;
  return (
    <>
      <PageHeader
        ruta="Operaciones y administración / Costos operativos"
        titulo="Gestión de Gastos de Ruta y Costos Operativos"
        descripcion="Control de egresos por diésel, peaje, viáticos y mantenimiento en ruta con conversión multimoneda"
        salir="corto"
      />
      <div className="page-body">
        <div className="kpi-grid">
          <Kpi tile icono={<Wallet />} label="Total gastos consolidados" valor={r && formatMonto(r.total)} sub={`${r?.cantidad ?? 0} registros en historial`} />
          <Kpi tile className="kpi-amber" icono={<Wallet />} label="Gasto en combustible / diésel" valor={r && formatMonto(r.combustible)} sub={`${pct}% del costo operativo`} />
          <Kpi tile className="kpi-purple" icono={<Wallet />} label="Peaje y viáticos de ruta" valor={r && formatMonto(r.peajes_viaticos)} sub="Gastos directos de despacho" />
          <div className="kpi kpi-dark">
            <div className="kpi-body">
              <div className="kpi-dark-top"><strong>Tasa Oficial Activa</strong></div>
              <small>Conversión automática</small>
              <div className="kpi-dark-value">{tcValor ? `1 USD = ${formatDec(tcValor)} Bs` : "Sin tipo de cambio"}</div>
              {puede(P.DIVISAS) && <button className="kpi-dark-btn" onClick={() => setDivisa(true)}><Settings />Configurar Divisa</button>}
            </div>
          </div>
        </div>

        {editable && (
          <form className="card quick-form" onSubmit={registrar}>
            <div className="card-header">
              <div className="card-title-group">
                <div className="icon-tile"><Wallet /></div>
                <div>
                  <h2 className="card-title">Formulario de Registro Rápido de Gastos de Ruta</h2>
                  <p className="card-sub">Asocie el gasto a un despacho activo; si registra en USD se convierte automáticamente según el tipo de cambio vigente ({tcValor ? `${formatDec(tcValor)} Bs/USD` : "sin T.C."})</p>
                </div>
              </div>
            </div>
            <div className="filter-row quick-row">
              <div className="field field-narrow">
                <label className="field-label" htmlFor="g-vinc">Vincular a</label>
                <select id="g-vinc" className="select" value={f.vincular} onChange={(e) => setF({ ...f, vincular: e.target.value as "viaje" | "camion" })}>
                  <option value="viaje">Viaje</option>
                  <option value="camion">Camión</option>
                </select>
              </div>
              {f.vincular === "viaje" ? (
                <div className="field field-wide">
                  <label className="field-label" htmlFor="g-viaje">N° de Viaje / Despacho</label>
                  <select id="g-viaje" className="select" required value={f.viaje} onChange={(e) => setF({ ...f, viaje: e.target.value })}>
                    <option value="">Seleccione el despacho</option>
                    {viajes.map((v) => <option key={v.id} value={v.id}>{v.codigo} · {v.tractocamion_placa}</option>)}
                  </select>
                </div>
              ) : (
                <div className="field field-wide">
                  <label className="field-label" htmlFor="g-veh">Placa del camión</label>
                  <select id="g-veh" className="select" required value={f.vehiculo} onChange={(e) => setF({ ...f, vehiculo: e.target.value })}>
                    <option value="">Seleccione el camión</option>
                    {camiones.map((v) => <option key={v.id} value={v.id}>{v.placa} · {v.marca}</option>)}
                  </select>
                </div>
              )}
              <div className="field">
                <label className="field-label" htmlFor="g-cat">Concepto del Gasto</label>
                <select id="g-cat" className="select" value={f.categoria} onChange={(e) => setF({ ...f, categoria: e.target.value as CategoriaGasto })}>
                  {CONCEPTOS.map((c) => <option key={c.valor} value={c.valor}>{c.texto}</option>)}
                </select>
              </div>
              <div className="field">
                <label className="field-label" htmlFor="g-monto">Monto</label>
                <input id="g-monto" className="input" type="number" min="0.01" step="0.01" required placeholder="Ej. 350.00"
                  value={f.monto} onChange={(e) => setF({ ...f, monto: e.target.value })} />
              </div>
              <div className="field field-narrow">
                <label className="field-label" htmlFor="g-mon">Moneda</label>
                <select id="g-mon" className="select" value={f.moneda} onChange={(e) => setF({ ...f, moneda: e.target.value as Moneda })}>
                  <option value="BOB">Bs</option>
                  <option value="USD">USD</option>
                </select>
              </div>
            </div>
            <div className="filter-row quick-row">
              <div className="field">
                <label className="field-label" htmlFor="g-fecha">Fecha del comprobante</label>
                <input id="g-fecha" className="input" type="date" required max={hoyISO()} value={f.fecha}
                  onChange={(e) => setF({ ...f, fecha: e.target.value })} />
              </div>
              <div className="field">
                <label className="field-label" htmlFor="g-comp">N° de factura o recibo</label>
                <input id="g-comp" className="input" maxLength={40} placeholder="Ej. F-001234" value={f.comprobante}
                  onChange={(e) => setF({ ...f, comprobante: e.target.value })} />
              </div>
              <div className="field field-wide">
                <label className="field-label" htmlFor="g-desc">Descripción</label>
                <input id="g-desc" className="input" maxLength={300} placeholder="Detalle del gasto" value={f.descripcion}
                  onChange={(e) => setF({ ...f, descripcion: e.target.value })} />
              </div>
              <button className="btn btn-primary" disabled={crear.isPending}>{crear.isPending ? "Guardando…" : "Registrar Gasto"}</button>
            </div>
            {error && <div className="inline-alert inline-red" role="alert">{error.message}</div>}
          </form>
        )}

        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><Wallet /></div>
              <div>
                <h2 className="card-title">Historial de Gastos Operativos de Ruta</h2>
                <p className="card-sub">Conversión multimoneda en tiempo real aplicando tipo de cambio vigente{tcValor ? ` (1 USD = ${formatDec(tcValor)} Bs)` : ""}</p>
              </div>
            </div>
            <span className="muted-strong">{data?.total ?? 0} gastos registrados</span>
          </div>
          <div className="filter-row">
            <div className="field">
              <label className="field-label" htmlFor="gf-desde">Desde</label>
              <input id="gf-desde" className="input" type="date" value={filtro.desde}
                onChange={(e) => { setFiltro({ ...filtro, desde: e.target.value }); setPage(1); }} />
            </div>
            <div className="field">
              <label className="field-label" htmlFor="gf-hasta">Hasta</label>
              <input id="gf-hasta" className="input" type="date" value={filtro.hasta}
                onChange={(e) => { setFiltro({ ...filtro, hasta: e.target.value }); setPage(1); }} />
            </div>
            <div className="field">
              <label className="field-label" htmlFor="gf-veh">Camión</label>
              <select id="gf-veh" className="select" value={filtro.vehiculo} onChange={(e) => { setFiltro({ ...filtro, vehiculo: e.target.value }); setPage(1); }}>
                <option value="">Todos</option>
                {camiones.map((v) => <option key={v.id} value={v.id}>{v.placa}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label" htmlFor="gf-viaje">Viaje</label>
              <select id="gf-viaje" className="select" value={filtro.viaje} onChange={(e) => { setFiltro({ ...filtro, viaje: e.target.value }); setPage(1); }}>
                <option value="">Todos</option>
                {todosViajes.map((v) => <option key={v.id} value={v.id}>{v.codigo}</option>)}
              </select>
            </div>
            <button type="button" className="btn btn-gray" onClick={() => { setFiltro({ desde: "", hasta: "", vehiculo: "", viaje: "" }); setPage(1); }}>
              Restablecer Filtros
            </button>
          </div>
          <div className="table-wrap">
            <table className="table table-md">
              <thead>
                <tr>
                  <th>Fecha</th><th>N° viaje</th><th>Placa</th><th>Concepto</th><th>Monto original</th>
                  <th>Monto convertido (Bs)</th><th>Estado</th>{editable && <th>Acciones</th>}
                </tr>
              </thead>
              <tbody>
                {data?.items.map((g: Gasto) => {
                  const c = concepto(g.categoria);
                  const [clase, texto] = ESTADO_GASTO[g.estado] ?? ESTADO_GASTO.REGISTRADO;
                  return (
                    <tr key={g.id}>
                      <td className="small-text">{formatFechaCorta(g.fecha)}</td>
                      <td>{g.viaje_codigo ? <span className="chip-code">{g.viaje_codigo}</span> : "—"}</td>
                      <td>{g.vehiculo_placa ? <span className="chip-placa">{g.vehiculo_placa}</span> : "—"}</td>
                      <td><span className={`pill pill-sq ${c.clase}`}>{c.texto}</span></td>
                      <td className="medium">{g.moneda === "USD" ? formatMonto(g.monto_original, "USD") : formatMonto(g.monto)}</td>
                      <td>
                        <div className="cell-stack">
                          <span className="strong">{formatMonto(g.monto)}</span>
                          <span className="cell-sub">{g.moneda === "USD" ? `T.C. aplicado: ${formatDec(g.tipo_cambio)} Bs/USD` : "Moneda base nacional (Bs)"}</span>
                        </div>
                      </td>
                      <td><span className={`pill pill-dot ${clase}`}>{texto}</span></td>
                      {editable && (
                        <td>
                          {g.estado !== "CONCILIADO" ? (
                            <div className="row-actions">
                              <button className="btn btn-soft" onClick={() => setEditar(g)}>Editar</button>
                              <button className="btn btn-soft" onClick={() => setEliminar(g)}>Eliminar</button>
                            </div>
                          ) : <span className="cell-sub" title="El viaje ya tiene la liquidación cerrada">Liquidado</span>}
                        </td>
                      )}
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando gastos…</div>}
            {errLista && <div className="table-empty" role="alert">{errLista.message}</div>}
            {data && data.items.length === 0 && (
              <div className="table-empty">{Object.values(filtro).some(Boolean) ? "No hay gastos que coincidan con los filtros." : "Aún no hay gastos registrados."}</div>
            )}
          </div>
          <div className="card-footer">
            <span>
              Mostrando {data?.items.length ?? 0} registros en el historial de gastos
              {data && data.total > data.page_size && (
                <>
                  {" · "}
                  <button className="btn btn-soft" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>{" "}
                  <button className="btn btn-soft" disabled={page * data.page_size >= data.total} onClick={() => setPage(page + 1)}>Siguiente</button>
                </>
              )}
            </span>
            <span>Tipo de cambio activo: los importes en USD se convierten con el tipo de cambio vigente a la fecha del gasto</span>
          </div>
        </section>
      </div>
      <DivisaModal abierto={divisa} onCerrar={() => setDivisa(false)} />
      <EditarGastoModal gasto={editar} onCerrar={() => setEditar(null)} />
      <ConfirmModal abierto={!!eliminar} onCerrar={() => setEliminar(null)} titulo="Eliminar gasto" textoConfirmar="Eliminar" peligro
        onConfirmar={async () => { await eliminarGasto.mutateAsync(eliminar!.id); toast("Gasto eliminado"); }}>
        Se eliminará el gasto de <strong>{eliminar && formatMonto(eliminar.monto)}</strong> ({eliminar && concepto(eliminar.categoria).texto},
        {" "}{eliminar && formatFechaCorta(eliminar.fecha)}). La eliminación queda registrada en la bitácora de auditoría.
      </ConfirmModal>
    </>
  );
}
