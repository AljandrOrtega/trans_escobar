import { useState } from "react";
import { ClipboardList, FileDown } from "lucide-react";
import { ApiError } from "../api/client";
import { liquidacionesApi } from "../api/endpoints";
import type { EstadoLiquidacion, Liquidacion } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { ConfirmModal } from "../components/ui/ConfirmModal";
import { Kpi } from "../components/ui/Kpi";
import { useToast } from "../components/ui/Toast";
import { useCerrarLiquidacion, useLiquidaciones, useReabrirLiquidacion } from "../hooks/useFinanzas";
import { HojaLiquidacionModal, type ObjetivoHoja } from "./liquidaciones/HojaLiquidacionModal";
import { useViajes } from "../hooks/useViajes";
import { formatDec, formatFechaCorta, formatMonto } from "../utils/format";

/**
 * UC-26 Liquidación final de fletes. No tiene diseño en Figma: se construyó con el mismo estilo
 * porque es el paso que conecta la boleta con la planilla de sueldos y el dashboard.
 */
export function LiquidacionesPage() {
  const { puede } = useAuth();
  const toast = useToast();
  const [estado, setEstado] = useState<EstadoLiquidacion | "">("");
  const [page, setPage] = useState(1);
  const { data, isLoading, error } = useLiquidaciones({ estado: estado || undefined, page, page_size: 25 });
  const cerradas = useLiquidaciones({ estado: "CERRADA", page_size: 1 }).data?.total;
  const completados = useViajes({ estado: ["COMPLETADO"], page_size: 200 }).data?.items ?? [];
  const listaBorrador = useLiquidaciones({ estado: "BORRADOR", page_size: 200 }).data;
  const todasBorrador = listaBorrador?.items ?? [];
  const borradores = listaBorrador?.total;
  const sinHoja = completados.filter((v) => !todasBorrador.some((l) => l.viaje_id === v.id));
  const cerrar = useCerrarLiquidacion();
  const reabrir = useReabrirLiquidacion();
  const editable = puede(P.LIQ);
  const [hoja, setHoja] = useState<ObjetivoHoja>(null);
  const [cerrarLiq, setCerrarLiq] = useState<Liquidacion | null>(null);
  const [reabrirLiq, setReabrirLiq] = useState<Liquidacion | null>(null);

  const accion = async (fn: () => Promise<unknown>, ok: string) => {
    try { await fn(); toast(ok); } catch (err) { toast((err as ApiError).message, "error"); }
  };

  return (
    <>
      <PageHeader ruta="Contabilidad / Liquidación de fletes" titulo="Liquidación Final de Fletes" salir="corto"
        descripcion="Hojas de liquidación por viaje: flete neto a cobrar, conciliación de viáticos y rentabilidad" />
      <div className="page-body">
        <div className="kpi-grid kpi-grid-3">
          <Kpi tile icono={<ClipboardList />} label="Viajes completados sin hoja" valor={sinHoja.length} sub="Boleta registrada, falta liquidar" />
          <Kpi color="var(--amber)" tint="#fffbeb" label="Liquidaciones en borrador" valor={borradores} sub="Pendientes de aprobación" />
          <Kpi color="var(--green)" tint="#f0fdf4" label="Liquidaciones cerradas" valor={cerradas} sub="Inalterables" />
        </div>

        {editable && sinHoja.length > 0 && (
          <section className="card" style={{ marginBottom: "1.5rem" }}>
            <div className="card-header"><div className="card-title-group"><div className="icon-tile"><ClipboardList /></div>
              <div><h2 className="card-title">Viajes pendientes de liquidar</h2><p className="card-sub">Se calcula con la tarifa vigente del cliente</p></div></div></div>
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Viaje</th><th>Cliente</th><th>Ruta</th><th>Toneladas netas</th><th>Acción</th></tr></thead>
                <tbody>
                  {sinHoja.map((v) => (
                    <tr key={v.id}>
                      <td><span className="chip-code">{v.codigo}</span></td><td className="strong small-strong">{v.cliente_razon_social}</td>
                      <td className="small-text">{v.ruta_nombre}</td><td className="medium">{formatDec(v.toneladas_netas)} Tn</td>
                      <td><button className="btn btn-soft" onClick={() => setHoja({ viajeId: v.id, codigo: v.codigo ?? "" })}>Generar hoja</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        <section className="card">
          <div className="card-header">
            <div className="card-title-group"><div className="icon-tile"><ClipboardList /></div>
              <div><h2 className="card-title">Hojas de liquidación</h2><p className="card-sub">Flete neto, viáticos y utilidad por viaje</p></div></div>
            <div className="card-tools">
              <label className="tool-label" htmlFor="l-e">Estado</label>
              <select id="l-e" className="select" value={estado} onChange={(e) => { setEstado(e.target.value as EstadoLiquidacion | ""); setPage(1); }}>
                <option value="">Todos</option><option value="BORRADOR">Borrador</option><option value="CERRADA">Cerrada</option>
              </select>
            </div>
          </div>
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Viaje</th><th>Fecha</th><th>Toneladas</th><th>Tarifa</th><th>Flete neto</th><th>Saldo viáticos</th><th>Utilidad</th><th>Estado</th><th>Acciones</th></tr></thead>
              <tbody>
                {data?.items.map((l) => (
                  <tr key={l.id}>
                    <td><span className="chip-code">{l.viaje_codigo}</span></td>
                    <td className="small-text">{formatFechaCorta(l.fecha_liquidacion)}</td>
                    <td className="medium">{formatDec(l.toneladas_netas)} Tn</td>
                    <td className="small-text">{formatDec(l.precio_tonelada)} {l.moneda_tarifa === "USD" ? "USD" : "Bs"}/Tn</td>
                    <td><div className="cell-stack"><span className="strong">{formatMonto(l.total_flete_neto)}</span>
                      {l.descuento_merma > 0 && <span className="cell-sub">Merma: −{formatMonto(l.descuento_merma)}</span>}</div></td>
                    <td className="small-text">{l.saldo_conductor > 0 ? `Devuelve ${formatMonto(l.saldo_conductor)}` : l.saldo_conductor < 0 ? `Reembolso ${formatMonto(-l.saldo_conductor)}` : "Sin saldo"}</td>
                    <td><div className="cell-stack"><span className={l.utilidad_viaje >= 0 ? "txt-green" : "txt-red"}>{formatMonto(l.utilidad_viaje)}</span>
                      <span className={`cell-sub ${l.margen_bajo ? "txt-red" : ""}`}>Margen {formatDec(l.margen_porcentaje)} %</span></div></td>
                    <td><span className={`pill pill-dot ${l.estado === "CERRADA" ? "pill-green" : "pill-amber"}`}>{l.estado === "CERRADA" ? "Cerrada" : "Borrador"}</span></td>
                    <td>
                      <div className="row-actions">
                        {editable && l.estado === "BORRADOR" && l.id && (
                          <>
                            <button className="btn btn-soft" onClick={() => setHoja({ viajeId: l.viaje_id, codigo: l.viaje_codigo ?? "", liquidacion: l })}>Editar</button>
                            <button className="btn btn-soft" onClick={() => setCerrarLiq(l)}>Aprobar y cerrar</button>
                          </>
                        )}
                        {puede(P.LIQ_REABRIR) && l.estado === "CERRADA" && l.id && (
                          <button className="btn btn-soft" onClick={() => setReabrirLiq(l)}>Reabrir</button>
                        )}
                        {l.id && <button className="btn btn-icon" title="Descargar PDF" onClick={() => accion(() => liquidacionesApi.descargarPdf(l.id!), "PDF descargado")}><FileDown size={16} /></button>}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando liquidaciones…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
            {data && data.items.length === 0 && <div className="table-empty">No hay hojas de liquidación con ese estado.</div>}
          </div>
          <div className="card-footer">
            <span>
              Mostrando {data?.items.length ?? 0} de {data?.total ?? 0} hojas
              {data && data.total > data.page_size && (
                <>
                  {" · "}
                  <button className="btn btn-soft" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>{" "}
                  <button className="btn btn-soft" disabled={page * data.page_size >= data.total} onClick={() => setPage(page + 1)}>Siguiente</button>
                </>
              )}
            </span>
            <span>Una liquidación cerrada solo puede reabrirla Gerencia</span>
          </div>
        </section>
      </div>

      <HojaLiquidacionModal objetivo={hoja} onCerrar={() => setHoja(null)} />
      <ConfirmModal abierto={!!cerrarLiq} onCerrar={() => setCerrarLiq(null)} titulo="Aprobar y cerrar liquidación"
        textoConfirmar="Aprobar y cerrar"
        onConfirmar={async () => { await cerrar.mutateAsync(cerrarLiq!.id!); toast(`Liquidación de ${cerrarLiq!.viaje_codigo} cerrada`); }}>
        La hoja de <strong>{cerrarLiq?.viaje_codigo}</strong> por <strong>{formatMonto(cerrarLiq?.total_flete_neto)}</strong> quedará
        <strong> inalterable</strong> y el viaje pasará a "Liquidado". Solo Gerencia podrá reabrirla.
      </ConfirmModal>
      <ConfirmModal abierto={!!reabrirLiq} onCerrar={() => setReabrirLiq(null)} titulo="Reabrir liquidación" eyebrow="Gerencia"
        textoConfirmar="Reabrir" pedirMotivo="Motivo de la reapertura" peligro
        onConfirmar={async (motivo) => { await reabrir.mutateAsync({ id: reabrirLiq!.id!, motivo }); toast(`Liquidación de ${reabrirLiq!.viaje_codigo} reabierta`); }}>
        La hoja de <strong>{reabrirLiq?.viaje_codigo}</strong> volverá a borrador para corregirla. No se puede reabrir si el viaje ya
        fue facturado o si la liquidación está en una planilla aprobada. La reapertura queda en la bitácora de auditoría.
      </ConfirmModal>
    </>
  );
}
