import { useMemo, useState } from "react";
import { ArrowRight, Receipt, Search } from "lucide-react";
import type { EstadoFactura, Factura, Viaje } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { Kpi } from "../components/ui/Kpi";
import { useDebounce } from "../hooks/useDebounce";
import { useFacturas, usePendientesFacturar } from "../hooks/useFinanzas";
import { formatDec, formatFechaCorta, formatMonto } from "../utils/format";
import { AnularFacturaModal, EmitirFacturaModal, PagoModal } from "./facturas/FacturaModales";
import { LibroVentasModal } from "./facturas/LibroVentasModal";

const ESTADO: Record<EstadoFactura, [string, string]> = {
  PENDIENTE: ["pill-amber", "Pendiente"], PARCIAL: ["pill-blue", "Pago parcial"], CANCELADA: ["pill-green", "Cobrada"], ANULADA: ["pill-red", "Anulada"],
};

/**
 * UC-27 Facturación y cuentas por cobrar. Sin diseño en Figma: sigue el estilo de las demás pantallas
 * (tarjetas de indicadores, tabla con encabezado e ícono, modales centrados).
 */
export function FacturacionPage() {
  const { puede } = useAuth();
  const editable = puede(P.FACTURAS);
  const [q, setQ] = useState("");
  const [estado, setEstado] = useState<EstadoFactura | "">("");
  const [page, setPage] = useState(1);
  const busqueda = useDebounce(q);
  const pendientes = usePendientesFacturar(undefined, 1).data;
  const { data, isLoading, error } = useFacturas({ q: busqueda || undefined, estado: estado || undefined, page, page_size: 25 });
  const conSaldo = useFacturas({ con_saldo: true, page_size: 200 }).data;
  const cobradas = useFacturas({ estado: "CANCELADA", page_size: 1 }).data?.total;
  const saldo = useMemo(() => (conSaldo?.items ?? []).reduce((a, f) => a + f.saldo_pendiente, 0), [conSaldo]);
  const [emitir, setEmitir] = useState<{ viaje: Viaje | null } | null>(null);
  const [pago, setPago] = useState<Factura | null>(null);
  const [anular, setAnular] = useState<Factura | null>(null);
  const [libro, setLibro] = useState(false);

  return (
    <>
      <PageHeader ruta="Contabilidad / Facturación y cobranza" titulo="Facturación y Cuentas por Cobrar"
        descripcion="Emisión de facturas de viajes liquidados, registro de pagos y abonos y control de saldos por cliente"
        acciones={<>
          {puede(P.REP_CONTABLES) && <button className="btn btn-outline" onClick={() => setLibro(true)}>Exportar Libro de Ventas</button>}
          {editable && <button className="btn btn-primary" disabled={!pendientes?.total} onClick={() => setEmitir({ viaje: null })}>+ Emitir Factura</button>}
        </>} />
      <div className="page-body">
        <div className="kpi-grid">
          <Kpi tile icono={<Receipt />} label="Viajes pendientes de facturar" valor={pendientes?.total} sub="Liquidación cerrada sin factura" />
          <Kpi color="var(--primary)" tint="#eff6ff" label="Facturas emitidas" valor={data && !q && !estado ? data.total : undefined} sub="Historial de facturación" />
          <Kpi color="var(--amber)" tint="#fffbeb" label="Saldo por cobrar" valor={conSaldo ? formatMonto(saldo) : undefined} sub={`${conSaldo?.total ?? 0} facturas con saldo`} />
          <Kpi color="var(--green)" tint="#f0fdf4" label="Facturas cobradas" valor={cobradas} sub="Canceladas en su totalidad" />
        </div>

        {!!pendientes?.items.length && (
          <section className="card" style={{ marginBottom: "1.5rem" }}>
            <div className="card-header">
              <div className="card-title-group"><div className="icon-tile"><Receipt /></div>
                <div><h2 className="card-title">Viajes liquidados pendientes de facturar</h2><p className="card-sub">Solo viajes con hoja de liquidación final cerrada</p></div></div>
              <span className="badge-count">{pendientes.total} viajes</span>
            </div>
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Viaje</th><th>Cliente corporativo</th><th>Ruta</th><th>Toneladas netas</th><th>Fecha de cierre</th><th>Acción</th></tr></thead>
                <tbody>
                  {pendientes.items.map((v) => (
                    <tr key={v.id}>
                      <td><span className="chip-code">{v.codigo}</span></td>
                      <td className="strong small-strong">{v.cliente_razon_social}</td>
                      <td><span className="route-inline">{v.origen}<ArrowRight />{v.destino}</span></td>
                      <td className="medium">{formatDec(v.toneladas_netas)} Tn</td>
                      <td className="small-text">{formatFechaCorta(v.fecha_cierre)}</td>
                      <td>{editable && <button className="btn btn-soft" onClick={() => setEmitir({ viaje: v })}>Facturar</button>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        <section className="card">
          <div className="card-header">
            <div className="card-title-group"><div className="icon-tile"><Receipt /></div>
              <div><h2 className="card-title">Facturas emitidas y cobranza</h2><p className="card-sub">Montos, pagos parciales y saldos pendientes</p></div></div>
            <div className="card-tools">
              <div className="search-wrap"><Search />
                <input className="input search search-md" placeholder="Buscar N° de factura o cliente..." value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
              </div>
              <label className="tool-label" htmlFor="fac-e">Estado</label>
              <select id="fac-e" className="select" value={estado} onChange={(e) => { setEstado(e.target.value as EstadoFactura | ""); setPage(1); }}>
                <option value="">Todos</option>
                {Object.entries(ESTADO).map(([k, [, t]]) => <option key={k} value={k}>{t}</option>)}
              </select>
            </div>
          </div>
          <div className="table-wrap">
            <table className="table table-lg">
              <thead><tr><th>N° factura</th><th>Cliente / NIT</th><th>Viaje</th><th>Emisión</th><th>Monto</th><th>Saldo pendiente</th><th>Estado</th><th>Acciones</th></tr></thead>
              <tbody>
                {data?.items.map((f) => {
                  const [clase, texto] = ESTADO[f.estado];
                  return (
                    <tr key={f.id}>
                      <td className="strong">{f.numero_factura}</td>
                      <td><div className="cell-stack"><span className="strong small-strong">{f.razon_social}</span><span className="cell-sub">NIT {f.nit}</span></div></td>
                      <td><span className="chip-code">{f.viaje_codigo}</span></td>
                      <td className="small-text">{formatFechaCorta(f.fecha_emision)}</td>
                      <td className="medium">{formatMonto(f.monto)}</td>
                      <td className={f.saldo_pendiente > 0 && f.estado !== "ANULADA" ? "strong txt-amber" : "cell-sub"}>{f.estado === "ANULADA" ? "—" : formatMonto(f.saldo_pendiente)}</td>
                      <td><span className={`pill pill-dot ${clase}`}>{texto}</span></td>
                      <td>
                        {editable && f.estado !== "ANULADA" && (
                          <div className="row-actions">
                            {f.saldo_pendiente > 0 && <button className="btn btn-soft" onClick={() => setPago(f)}>Registrar pago</button>}
                            {f.estado === "PENDIENTE" && <button className="btn btn-soft btn-soft-red" onClick={() => setAnular(f)}>Anular</button>}
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando facturas…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
            {data && data.items.length === 0 && <div className="empty-state"><strong>Sin facturas</strong>No hay facturas que coincidan con el filtro.</div>}
          </div>
          <div className="card-footer">
            <span>
              Mostrando {data?.items.length ?? 0} de {data?.total ?? 0} facturas
              {data && data.total > data.page_size && (
                <>
                  {" · "}
                  <button className="btn btn-soft" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>{" "}
                  <button className="btn btn-soft" disabled={page * data.page_size >= data.total} onClick={() => setPage(page + 1)}>Siguiente</button>
                </>
              )}
            </span>
            <span>El monto facturado debe coincidir con el flete neto de la liquidación</span>
          </div>
        </section>
      </div>

      <EmitirFacturaModal abierto={!!emitir} viaje={emitir?.viaje ?? null} pendientes={pendientes?.items ?? []} onCerrar={() => setEmitir(null)} />
      <PagoModal factura={pago} onCerrar={() => setPago(null)} />
      <AnularFacturaModal factura={anular} onCerrar={() => setAnular(null)} />
      <LibroVentasModal abierto={libro} onCerrar={() => setLibro(false)} />
    </>
  );
}
