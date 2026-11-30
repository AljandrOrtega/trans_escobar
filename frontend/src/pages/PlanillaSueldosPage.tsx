import { useMemo, useState } from "react";
import { Check, FileText } from "lucide-react";
import { ApiError } from "../api/client";
import type { FormatoExport, PlanillaDetalle } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { ConfirmModal } from "../components/ui/ConfirmModal";
import { iniciales } from "../components/ui/Pills";
import { useToast } from "../components/ui/Toast";
import { useAprobarDetallePlanilla, useGenerarPlanilla, usePagarPlanilla, usePlanilla, usePlanillas } from "../hooks/useFinanzas";
import { formatMonto, nombreMes } from "../utils/format";
import { CATEGORIAS } from "./conductores/ConductorDrawer";
import { AjusteModal } from "./planillas/AjusteModal";
import { ExportarModal } from "./planillas/ExportarModal";

/** Últimos 12 meses, del más reciente al más antiguo. */
function periodos() {
  const d = new Date();
  return Array.from({ length: 12 }, (_, i) => {
    const x = new Date(d.getFullYear(), d.getMonth() - i, 1);
    return { anio: x.getFullYear(), mes: x.getMonth() + 1 };
  });
}

/** UC-15 Planilla mensual de sueldos y viáticos + UC-16 exportación. */
export function PlanillaSueldosPage() {
  const { usuario, puede } = useAuth();
  const toast = useToast();
  const opciones = useMemo(periodos, []);
  const [sel, setSel] = useState(`${opciones[0].anio}-${opciones[0].mes}`);
  const [anio, mes] = sel.split("-").map(Number);
  const lista = usePlanillas().data;
  const id = lista?.find((p) => p.anio === anio && p.mes === mes)?.id;
  const { data: p, isLoading } = usePlanilla(id);
  const generar = useGenerarPlanilla();
  const aprobar = useAprobarDetallePlanilla();
  const [error, setError] = useState<ApiError | null>(null);
  const [exportar, setExportar] = useState<FormatoExport | null>(null);
  const [ajuste, setAjuste] = useState<PlanillaDetalle | null>(null);
  const [pagar, setPagar] = useState(false);
  const pagarPlanilla = usePagarPlanilla();
  const editable = puede(P.PLANILLAS);

  async function onGenerar() {
    setError(null);
    try {
      await generar.mutateAsync({ anio, mes });
      toast(`Planilla de ${nombreMes(mes, anio)} calculada`);
    } catch (err) {
      setError(err as ApiError);
    }
  }
  async function onAprobar(detalleId: number, aprobado: boolean) {
    if (!p) return;
    setError(null);
    try {
      const r = await aprobar.mutateAsync({ id: p.id, detalleId, aprobado });
      if (r.estado === "PENDIENTE_PAGO") toast("Todos los pagos aprobados: la planilla queda lista para exportar");
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const borrador = p?.estado === "BORRADOR";
  return (
    <>
      <PageHeader
        ruta="Contabilidad / Sueldos y viáticos"
        titulo="Planilla Mensual de Sueldos y Viáticos"
        descripcion="Cálculo y consolidación de pagos a choferes según viajes liquidados en el mes"
        salir="corto"
      />
      <div className="page-body">
        <div className="filter-card">
          <div className="filter-row planilla-tools">
            <div className="field field-period">
              <label className="field-label" htmlFor="periodo">Periodo Mensual Activo</label>
              <select id="periodo" className="select" value={sel} onChange={(e) => setSel(e.target.value)}>
                {opciones.map((o) => <option key={`${o.anio}-${o.mes}`} value={`${o.anio}-${o.mes}`}>{nombreMes(o.mes, o.anio)}</option>)}
              </select>
            </div>
            {editable && (
              <button className="btn btn-primary" onClick={onGenerar} disabled={generar.isPending || (!!p && !borrador)}>
                {generar.isPending ? "Calculando…" : "Generar Planilla del Periodo"}
              </button>
            )}
            {p && (
              <span className={`pill pill-dot ${p.estado === "PAGADA" ? "pill-green" : p.estado === "PENDIENTE_PAGO" ? "pill-blue" : "pill-amber"}`}>
                {p.estado === "PAGADA" ? "Pagada" : p.estado === "PENDIENTE_PAGO" ? "Aprobada · pendiente de pago" : "Borrador"}
              </span>
            )}
            {p?.estado === "PENDIENTE_PAGO" && puede(P.PLANILLAS_PAGAR) && (
              <button className="btn btn-primary" onClick={() => setPagar(true)}>Registrar pago</button>
            )}
            <span className="spacer" />
            <button className="btn btn-outline btn-export" disabled={!p} onClick={() => setExportar("pdf")}>Exportar a PDF</button>
            <button className="btn btn-outline btn-export" disabled={!p} onClick={() => setExportar("xlsx")}>Exportar a Excel</button>
          </div>
          {error && <div className="inline-alert inline-red" role="alert">{error.message}</div>}
        </div>

        <div className="summary-bar">
          <div><small>Choferes incluidos</small><strong>{p?.choferes ?? "–"}</strong></div>
          <div><small>Viajes liquidados</small><strong>{p?.viajes_liquidados ?? "–"}</strong></div>
          <div><small>Total bruto calculado</small><strong>{p ? formatMonto(p.total_bruto) : "–"}</strong></div>
          <div><small>Total líquido del periodo</small><strong>{p ? formatMonto(p.total_liquido) : "–"}</strong></div>
          <div><small>Pagos aprobados</small><strong>{p ? `${p.pagos_aprobados} / ${p.choferes}` : "–"}</strong></div>
        </div>

        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><FileText /></div>
              <div>
                <h2 className="card-title">Cuadro Resumen de Planilla Calculada</h2>
                <p className="card-sub">{nombreMes(mes, anio)} · Sueldos, comisiones y rendición de viáticos</p>
              </div>
            </div>

          </div>
          <div className="table-wrap">
            <table className="table table-xl">
              <thead>
                <tr>
                  <th>Nombre del chofer</th><th>Viajes liquidados en el periodo</th><th>Sueldo base / comisión por fletes (Bs.)</th>
                  <th>Bonificaciones extra</th><th>Descuentos (viáticos no rendidos)</th><th>Sueldo líquido</th><th>Aprobación</th>
                </tr>
              </thead>
              <tbody>
                {p?.detalles.map((d) => (
                  <tr key={d.id}>
                    <td>
                      <div className="person">
                        <span className="avatar">{iniciales(d.conductor_nombre)}</span>
                        <div className="cell-stack">
                          <span className="strong">{d.conductor_nombre}</span>
                          <span className="cell-sub">{(CATEGORIAS[d.conductor_categoria] ?? `Categoría ${d.conductor_categoria}`).replace(" - ", " · ")}</span>
                        </div>
                      </div>
                    </td>
                    <td><span className="round-badge">{d.cantidad_viajes}</span></td>
                    <td>
                      <div className="base-com">
                        <div><small>Sueldo base</small><b>{formatMonto(d.sueldo_base)}</b></div>
                        <span>+</span>
                        <div><small>Comisión</small><b>{formatMonto(d.comisiones)}</b></div>
                      </div>
                    </td>
                    <td className="txt-green">+ {formatMonto(d.bonificaciones_total)}</td>
                    <td className={d.descuentos_total > 0 ? "txt-red" : "txt-muted"}>- {formatMonto(d.descuentos_total)}</td>
                    <td><div className="neto-box"><small>Total neto</small><strong>{formatMonto(d.liquido_pagable)}</strong></div></td>
                    <td>
                      <div className="row-actions">
                        {d.aprobado ? (
                          <button className="pill pill-green pill-btn" disabled={!borrador || !editable} onClick={() => onAprobar(d.id, false)}
                            title={borrador ? "Revertir aprobación" : undefined}><Check size={14} strokeWidth={3} />Aprobado</button>
                        ) : (
                          <button className="btn btn-soft" disabled={!editable || aprobar.isPending} onClick={() => onAprobar(d.id, true)}>Aprobar pago</button>
                        )}
                        {editable && borrador && !d.aprobado && (
                          <button className="btn btn-soft" onClick={() => setAjuste(d)}>Modificar Concepto</button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando planilla…</div>}
            {!id && lista && (
              <div className="empty-state">
                <strong>Sin planilla para {nombreMes(mes, anio)}</strong>
                Genere la planilla del periodo para calcular sueldos, comisiones y viáticos de los choferes.
              </div>
            )}
          </div>
          <div className="card-footer">
            <span>{p?.detalles.length ?? 0} conductores incluidos en la planilla de {nombreMes(mes, anio)}
              {p && p.viajes_pendientes_liquidar > 0 && ` · ${p.viajes_pendientes_liquidar} viajes del mes aún sin liquidar`}</span>
            <span>Los periodos cerrados no admiten modificaciones</span>
          </div>
        </section>
      </div>
      <ExportarModal planilla={p} formato={exportar} onCerrar={() => setExportar(null)} responsable={usuario?.nombre_completo ?? ""} />
      <AjusteModal planillaId={p?.id} detalle={ajuste} onCerrar={() => setAjuste(null)} />
      <ConfirmModal abierto={pagar} onCerrar={() => setPagar(false)} titulo="Registrar pago de planilla" eyebrow="Gerencia"
        textoConfirmar="Registrar pago"
        onConfirmar={async () => { await pagarPlanilla.mutateAsync(p!.id); toast(`Planilla de ${nombreMes(mes, anio)} marcada como pagada`); }}>
        Se registrará el pago de <strong>{p?.choferes} choferes</strong> por un total de <strong>{formatMonto(p?.total_liquido)}</strong>
        {" "}({nombreMes(mes, anio)}). La planilla quedará como "Pagada" y la acción se registra en la bitácora.
      </ConfirmModal>
    </>
  );
}
