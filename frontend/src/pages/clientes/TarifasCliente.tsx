import { useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import type { Tarifa } from "../../api/types";
import { useToast } from "../../components/ui/Toast";
import { ConfirmModal } from "../../components/ui/ConfirmModal";
import { useAjustarTarifa, useCrearTarifa, useDesactivarTarifa, useProductos, useRutas, useTarifas } from "../../hooks/useComercial";
import { formatFechaCorta, formatMonto, hoyISO } from "../../utils/format";

/**
 * UC-25 Gestionar tarifas por producto/grano y ruta de un cliente ya registrado:
 * lista las tarifas vigentes, permite registrar una "Nueva Tarifa" y "Ajustar Tarifa" (flujo alternativo A).
 */
export function TarifasCliente({ clienteId }: { clienteId: number }) {
  const toast = useToast();
  const { data, isLoading } = useTarifas({ cliente_id: clienteId, solo_vigentes: true, page_size: 100 });
  const productos = useProductos().data ?? [];
  const rutas = useRutas().data ?? [];
  const crear = useCrearTarifa();
  const ajustar = useAjustarTarifa();
  const [nueva, setNueva] = useState<{ producto: string; ruta: string; precio: string; desde: string } | null>(null);
  const [ajuste, setAjuste] = useState<{ tarifa: Tarifa; precio: string; desde: string } | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [baja, setBaja] = useState<Tarifa | null>(null);
  const desactivar = useDesactivarTarifa();

  async function guardarNueva(e: FormEvent) {
    e.preventDefault();
    if (!nueva) return;
    setError(null);
    try {
      await crear.mutateAsync({ cliente_id: clienteId, producto_id: Number(nueva.producto), ruta_id: nueva.ruta ? Number(nueva.ruta) : null,
        precio_tonelada: Number(nueva.precio), moneda: "BOB", vigente_desde: nueva.desde });
      toast("Tarifa registrada");
      setNueva(null);
    } catch (err) {
      setError(err as ApiError);
    }
  }

  async function guardarAjuste(e: FormEvent) {
    e.preventDefault();
    if (!ajuste) return;
    setError(null);
    try {
      await ajustar.mutateAsync({ id: ajuste.tarifa.id, data: { precio_tonelada: Number(ajuste.precio), vigente_desde: ajuste.desde } });
      toast("Tarifa ajustada; aplica a los viajes desde la nueva vigencia");
      setAjuste(null);
    } catch (err) {
      setError(err as ApiError);
    }
  }

  return (
    <div className="tarifas-cliente">
      <div className="tarifas-head">
        <div className="drawer-section-title">Tarifas vigentes por producto y ruta</div>
        {!nueva && (
          <button type="button" className="btn btn-soft" onClick={() => {
            setError(null); setAjuste(null);
            setNueva({ producto: String(productos[0]?.id ?? ""), ruta: "", precio: "", desde: hoyISO() });
          }}>+ Nueva Tarifa</button>
        )}
      </div>

      <div className="tarifa-list">
        {isLoading && <div className="cell-sub">Cargando tarifas…</div>}
        {data && data.items.length === 0 && <div className="cell-sub">El cliente no tiene tarifas vigentes.</div>}
        {data?.items.map((t) => (
          <div key={t.id} className="tarifa-row">
            {ajuste?.tarifa.id === t.id ? (
              <form className="tarifa-form" onSubmit={guardarAjuste}>
                <span className="strong">{t.producto_nombre} · {t.ruta_nombre ?? "Todas las rutas"}</span>
                <span className="cell-sub">Valor actual: {formatMonto(t.precio_tonelada, t.moneda === "USD" ? "USD" : "Bs")} / Tn</span>
                <div className="inline-form">
                  <input className="input" type="number" min="0.01" step="0.01" required placeholder="Nuevo valor por Tn"
                    aria-label="Nuevo valor por tonelada" value={ajuste.precio} onChange={(e) => setAjuste({ ...ajuste, precio: e.target.value })} />
                  <input className="input" type="date" required aria-label="Vigente desde" min={t.vigente_desde}
                    value={ajuste.desde} onChange={(e) => setAjuste({ ...ajuste, desde: e.target.value })} />
                  <button className="btn btn-primary" disabled={ajustar.isPending}>Guardar</button>
                  <button type="button" className="btn btn-outline" onClick={() => setAjuste(null)}>Cancelar</button>
                </div>
              </form>
            ) : (
              <>
                <div className="cell-stack">
                  <span className="strong">{t.producto_nombre} · {t.ruta_nombre ?? "Todas las rutas"}</span>
                  <span className="cell-sub">Vigente desde {formatFechaCorta(t.vigente_desde)}</span>
                </div>
                <strong className="mono-num">{formatMonto(t.precio_tonelada, t.moneda === "USD" ? "USD" : "Bs")} / Tn</strong>
                <button type="button" className="btn btn-soft" onClick={() => {
                  setError(null); setNueva(null);
                  setAjuste({ tarifa: t, precio: String(t.precio_tonelada), desde: hoyISO() });
                }}>Ajustar Tarifa</button>
                <button type="button" className="btn btn-soft" onClick={() => setBaja(t)}>Desactivar</button>
              </>
            )}
          </div>
        ))}
      </div>

      {nueva && (
        <form className="tarifa-form tarifa-nueva" onSubmit={guardarNueva}>
          <div className="form-grid">
            <div className="field">
              <label className="field-label" htmlFor="t-prod">Producto / grano *</label>
              <select id="t-prod" className="select" required value={nueva.producto} onChange={(e) => setNueva({ ...nueva, producto: e.target.value })}>
                {productos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label" htmlFor="t-ruta">Ruta (origen → destino)</label>
              <select id="t-ruta" className="select" value={nueva.ruta} onChange={(e) => setNueva({ ...nueva, ruta: e.target.value })}>
                <option value="">Todas las rutas (tarifa general)</option>
                {rutas.map((r) => <option key={r.id} value={r.id}>{r.nombre}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label" htmlFor="t-precio">Tarifa por tonelada (Bs/Tn) *</label>
              <input id="t-precio" className="input" type="number" min="0.01" step="0.01" required placeholder="45.00"
                value={nueva.precio} onChange={(e) => setNueva({ ...nueva, precio: e.target.value })} />
            </div>
            <div className="field">
              <label className="field-label" htmlFor="t-desde">Vigente desde *</label>
              <input id="t-desde" className="input" type="date" required value={nueva.desde}
                onChange={(e) => setNueva({ ...nueva, desde: e.target.value })} />
            </div>
          </div>
          <div className="inline-form tarifa-actions">
            <button type="button" className="btn btn-outline" onClick={() => setNueva(null)}>Cancelar</button>
            <button className="btn btn-primary" disabled={crear.isPending}>{crear.isPending ? "Guardando…" : "Guardar Tarifa"}</button>
          </div>
        </form>
      )}

      {error && <div className="alert alert-error" role="alert">{error.message}</div>}

      <ConfirmModal abierto={!!baja} onCerrar={() => setBaja(null)} titulo="Desactivar tarifa" textoConfirmar="Desactivar" peligro
        onConfirmar={async () => { await desactivar.mutateAsync(baja!.id); toast("Tarifa desactivada"); }}>
        La tarifa de <strong>{baja?.producto_nombre} · {baja?.ruta_nombre ?? "todas las rutas"}</strong> dejará de aplicarse a nuevos viajes y
        liquidaciones. Las liquidaciones ya calculadas no cambian.
      </ConfirmModal>
    </div>
  );
}
