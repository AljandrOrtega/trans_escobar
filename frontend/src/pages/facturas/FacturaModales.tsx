import { useEffect, useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { ApiError } from "../../api/client";
import { liquidacionesApi } from "../../api/endpoints";
import type { Factura, FormaPago, Viaje } from "../../api/types";
import { InputField, SelectField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../components/ui/Toast";
import { useClientes } from "../../hooks/useComercial";
import { useAnularFactura, useCrearFactura, useFactura, useRegistrarPago } from "../../hooks/useFinanzas";
import { etiqueta, formatDec, formatFechaCorta, formatMonto, hoyISO } from "../../utils/format";

/** UC-27 flujo principal: emitir la factura de un viaje con liquidación cerrada. */
export function EmitirFacturaModal({ viaje, pendientes, abierto, onCerrar }: {
  viaje: Viaje | null; pendientes: Viaje[]; abierto: boolean; onCerrar: () => void;
}) {
  const toast = useToast();
  const crear = useCrearFactura();
  const clientes = useClientes({ page_size: 200 }).data?.items ?? [];
  const [f, setF] = useState({ viaje: "", numero: "", fecha: "", concepto: "" });
  const [error, setError] = useState<ApiError | null>(null);
  useEffect(() => {
    if (abierto) {
      setF({ viaje: viaje ? String(viaje.id) : pendientes[0] ? String(pendientes[0].id) : "", numero: "", fecha: hoyISO(), concepto: "" });
      setError(null);
    }
  }, [abierto, viaje]); // eslint-disable-line react-hooks/exhaustive-deps

  const sel = pendientes.find((v) => String(v.id) === f.viaje);
  const cliente = clientes.find((c) => c.id === sel?.cliente_id);
  // El monto de la factura es el flete neto de la hoja de liquidación cerrada
  const liq = useQuery({ queryKey: ["liquidaciones", "viaje", sel?.id], queryFn: () => liquidacionesApi.porViaje(sel!.id), enabled: !!sel });

  async function guardar(e: FormEvent) {
    e.preventDefault();
    if (!sel || !liq.data || !cliente) return;
    setError(null);
    try {
      const fac = await crear.mutateAsync({ viaje_id: sel.id, numero_factura: f.numero, nit: cliente.nit, fecha_emision: f.fecha,
        monto: liq.data.total_flete_neto, concepto: f.concepto || null });
      toast(`Factura ${fac.numero_factura} emitida por ${formatMonto(fac.monto)}`);
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  return (
    <Modal abierto={abierto} onCerrar={onCerrar} ancho="57.5rem" eyebrow="Facturación" titulo="Emitir factura del flete"
      subtitulo="La factura toma el flete neto de la hoja de liquidación cerrada del viaje."
      pie={
        <>
          <span className="spacer" />
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-factura" className="btn btn-primary" disabled={crear.isPending || !liq.data}>
            {crear.isPending ? "Guardando…" : "Registrar Factura"}
          </button>
        </>
      }>
      <form id="form-factura" className="form-grid" onSubmit={guardar}>
        <SelectField className="span-2" label="Viaje liquidado a facturar" requerido value={f.viaje} onChange={(e) => setF({ ...f, viaje: e.target.value })}>
          {!pendientes.length && <option value="">No hay viajes pendientes de facturar</option>}
          {pendientes.map((v) => <option key={v.id} value={v.id}>{v.codigo} · {v.cliente_razon_social} · {v.origen} → {v.destino}</option>)}
        </SelectField>
        <InputField label="Número de factura" requerido placeholder="Ej. 000123" value={f.numero} onChange={(e) => setF({ ...f, numero: e.target.value })}
          error={error?.campo("numero_factura")} />
        <InputField label="Fecha de emisión" requerido type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} />
        <InputField className="span-2" label="Concepto" placeholder={sel ? `Servicio de transporte de ${sel.producto_nombre}, ${sel.ruta_nombre} (${sel.codigo})` : "Concepto de la factura"}
          value={f.concepto} onChange={(e) => setF({ ...f, concepto: e.target.value })} />
        <div className="info-tiles span-2">
          <div><small>Razón social</small><strong>{cliente?.razon_social ?? "—"}</strong></div>
          <div><small>NIT</small><strong>{cliente?.nit ?? "—"}</strong></div>
          <div><small>Toneladas netas</small><strong>{sel ? `${formatDec(sel.toneladas_netas)} Tn` : "—"}</strong></div>
        </div>
        <div className="cost-total span-2">
          <div><small>Monto a facturar (flete neto liquidado)</small><strong>{liq.data ? formatMonto(liq.data.total_flete_neto) : liq.isLoading ? "Calculando…" : "—"}</strong></div>
          <span>{liq.data ? `${formatDec(liq.data.toneladas_netas)} Tn × ${formatDec(liq.data.precio_tonelada)} − merma ${formatDec(liq.data.descuento_merma)}` : ""}</span>
        </div>
        {error && !error.errors.length && <div className="alert alert-error span-2" role="alert">{error.message}</div>}
      </form>
    </Modal>
  );
}

const FORMAS: FormaPago[] = ["TRANSFERENCIA", "DEPOSITO", "EFECTIVO", "CHEQUE"];

/** UC-27 flujo alternativo A: pago total o abono parcial de una factura. */
export function PagoModal({ factura, onCerrar }: { factura: Factura | null; onCerrar: () => void }) {
  const toast = useToast();
  const pagar = useRegistrarPago();
  const det = useFactura(factura?.id).data;
  const [f, setF] = useState({ fecha: "", monto: "", forma: "TRANSFERENCIA" as FormaPago, referencia: "" });
  const [error, setError] = useState<ApiError | null>(null);
  useEffect(() => {
    if (factura) {
      setF({ fecha: hoyISO(), monto: String(factura.saldo_pendiente), forma: "TRANSFERENCIA", referencia: "" });
      setError(null);
    }
  }, [factura]);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    if (!factura) return;
    setError(null);
    try {
      const r = await pagar.mutateAsync({ id: factura.id, data: { fecha: f.fecha, monto: Number(f.monto), forma_pago: f.forma, referencia: f.referencia || null } });
      toast(r.saldo_pendiente > 0 ? `Abono registrado. Saldo: ${formatMonto(r.saldo_pendiente)}` : `Factura ${r.numero_factura} cancelada`);
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  return (
    <Modal abierto={!!factura} onCerrar={onCerrar} ancho="57.5rem" eyebrow="Cobranza" titulo="Registrar pago o abono"
      subtitulo={factura ? `Factura ${factura.numero_factura} · ${factura.razon_social}` : undefined}
      pie={
        <>
          <span className="spacer" />
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-pago" className="btn btn-primary" disabled={pagar.isPending}>{pagar.isPending ? "Guardando…" : "Registrar Pago"}</button>
        </>
      }>
      <form id="form-pago" className="form-grid" onSubmit={guardar}>
        <div className="info-tiles span-2">
          <div><small>Monto facturado</small><strong>{formatMonto(factura?.monto)}</strong></div>
          <div><small>Saldo pendiente</small><strong>{formatMonto(factura?.saldo_pendiente)}</strong></div>
          <div><small>Emisión</small><strong>{formatFechaCorta(factura?.fecha_emision)}</strong></div>
        </div>
        <InputField label="Fecha del pago" requerido type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} />
        <InputField label="Monto recibido (Bs)" requerido type="number" min="0.01" step="0.01" max={factura?.saldo_pendiente}
          value={f.monto} onChange={(e) => setF({ ...f, monto: e.target.value })} error={error?.campo("monto")} />
        <SelectField label="Forma de pago" requerido value={f.forma} onChange={(e) => setF({ ...f, forma: e.target.value as FormaPago })}>
          {FORMAS.map((x) => <option key={x} value={x}>{etiqueta(x)}</option>)}
        </SelectField>
        <InputField label="Referencia / N° de comprobante" placeholder="Ej. TRF-88412" value={f.referencia} onChange={(e) => setF({ ...f, referencia: e.target.value })} />
        {!!det?.pagos.length && (
          <div className="comp-list span-2">
            <div className="comp-head"><strong>Pagos registrados</strong><span>{det.pagos.length} movimientos</span></div>
            {det.pagos.map((p) => (
              <div key={p.id} className="comp-row">
                <div><strong>{formatMonto(p.monto)}</strong><small>{formatFechaCorta(p.fecha)} · {etiqueta(p.forma_pago)}{p.referencia ? ` · ${p.referencia}` : ""}</small></div>
              </div>
            ))}
          </div>
        )}
        {error && !error.errors.length && <div className="alert alert-error span-2" role="alert">{error.message}</div>}
      </form>
    </Modal>
  );
}

/** Anulación de factura (queda en la bitácora con su motivo). */
export function AnularFacturaModal({ factura, onCerrar }: { factura: Factura | null; onCerrar: () => void }) {
  const toast = useToast();
  const anular = useAnularFactura();
  const [motivo, setMotivo] = useState("");
  const [error, setError] = useState<ApiError | null>(null);
  useEffect(() => { setMotivo(""); setError(null); }, [factura]);
  async function guardar(e: FormEvent) {
    e.preventDefault();
    if (!factura) return;
    try {
      await anular.mutateAsync({ id: factura.id, motivo });
      toast(`Factura ${factura.numero_factura} anulada; el viaje vuelve a estar pendiente de facturar`);
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }
  return (
    <Modal abierto={!!factura} onCerrar={onCerrar} ancho="45rem" eyebrow="Anulación" titulo="Anular factura"
      subtitulo={factura ? `Factura ${factura.numero_factura} · ${formatMonto(factura.monto)}` : undefined}>
      <form className="divisa-form" onSubmit={guardar}>
        <InputField label="Motivo de la anulación" requerido minLength={5} placeholder="Ej. Error en la razón social" value={motivo}
          onChange={(e) => setMotivo(e.target.value)} />
        <div className="rule-box rule-red"><strong>Registro inalterable</strong>La anulación queda en la bitácora de auditoría. Una factura con pagos no puede anularse.</div>
        {error && <div className="alert alert-error" role="alert">{error.message}</div>}
        <div className="modal-actions">
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button className="btn btn-danger" disabled={anular.isPending}>{anular.isPending ? "Anulando…" : "Anular Factura"}</button>
        </div>
      </form>
    </Modal>
  );
}
