import { useEffect, useMemo, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import type { Liquidacion, RegularizacionSaldo } from "../../api/types";
import { InputField, SelectField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../components/ui/Toast";
import { useDebounce } from "../../hooks/useDebounce";
import { useActualizarLiquidacion, useCrearLiquidacion, usePreviewLiquidacion } from "../../hooks/useFinanzas";
import { formatDec, formatMonto, hoyISO } from "../../utils/format";

/** Qué se liquida: un viaje sin hoja (nueva) o una hoja en borrador (edición). */
export type ObjetivoHoja = { viajeId: number; codigo: string; liquidacion?: Liquidacion } | null;

const VACIO = { fecha: "", merma: "0", retenciones: "0", detalle: "", regularizacion: "PLANILLA" as RegularizacionSaldo, observaciones: "" };

/**
 * UC-26 Hoja de liquidación final: el Contador registra la merma indicada por el cliente, las retenciones y cómo se
 * regulariza el saldo de viáticos; el sistema recalcula en vivo flete neto, conciliación y utilidad antes de guardar.
 */
export function HojaLiquidacionModal({ objetivo, onCerrar }: { objetivo: ObjetivoHoja; onCerrar: () => void }) {
  const toast = useToast();
  const crear = useCrearLiquidacion();
  const actualizar = useActualizarLiquidacion();
  const [f, setF] = useState(VACIO);
  const [error, setError] = useState<ApiError | null>(null);
  const edicion = !!objetivo?.liquidacion;

  useEffect(() => {
    setError(null);
    const l = objetivo?.liquidacion;
    setF(l ? {
      fecha: l.fecha_liquidacion, merma: String(l.descuento_merma), retenciones: String(l.retenciones),
      detalle: l.detalle_retenciones ?? "", observaciones: l.observaciones ?? "",
      regularizacion: l.regularizacion_saldo === "NINGUNA" ? "PLANILLA" : l.regularizacion_saldo,
    } : { ...VACIO, fecha: hoyISO() });
  }, [objetivo]);

  // Datos que se envían (y con los que se previsualiza el cálculo)
  const datos = useMemo(() => objetivo ? {
    viaje_id: objetivo.viajeId, fecha_liquidacion: f.fecha || null,
    descuento_merma: Number(f.merma) || 0, retenciones: Number(f.retenciones) || 0,
    detalle_retenciones: f.detalle.trim() || null, regularizacion_saldo: f.regularizacion,
    observaciones: f.observaciones.trim() || null,
  } : undefined, [objetivo, f]);
  const previa = usePreviewLiquidacion(useDebounce(datos, 400));
  const p = previa.data;
  const haySaldo = p && p.saldo_conductor !== 0;

  async function guardar(e: FormEvent) {
    e.preventDefault();
    if (!objetivo || !datos) return;
    setError(null);
    try {
      if (objetivo.liquidacion?.id) {
        const { viaje_id: _, ...resto } = datos;
        await actualizar.mutateAsync({ id: objetivo.liquidacion.id, data: resto });
        toast(`Hoja de ${objetivo.codigo} actualizada`);
      } else {
        await crear.mutateAsync(datos);
        toast(`Hoja de ${objetivo.codigo} generada en borrador`);
      }
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const pendiente = crear.isPending || actualizar.isPending;
  const set = (k: keyof typeof VACIO) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <Modal abierto={!!objetivo} onCerrar={onCerrar} ancho="62rem" eyebrow="Liquidación de flete"
      titulo={edicion ? "Editar hoja de liquidación" : "Generar hoja de liquidación"}
      subtitulo={objetivo ? `${objetivo.codigo} · queda en borrador hasta que se apruebe y cierre` : undefined}
      pie={
        <>
          <span className="spacer" />
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-hoja" className="btn btn-primary" disabled={pendiente || !!previa.error}>
            {pendiente ? "Guardando…" : edicion ? "Guardar cambios" : "Generar hoja"}
          </button>
        </>
      }>
      <div className="hoja-grid">
        <form id="form-hoja" className="form-grid" onSubmit={guardar}>
          <InputField label="Fecha de liquidación" requerido type="date" required max={hoyISO()} value={f.fecha} onChange={set("fecha")}
            error={error?.campo("fecha_liquidacion")} />
          <InputField label="Descuento por merma (Bs)" type="number" min="0" step="0.01" value={f.merma} onChange={set("merma")}
            extra={<span className="field-hint muted">Valor indicado por el cliente</span>} error={error?.campo("descuento_merma")} />
          <InputField label="Retenciones (Bs)" type="number" min="0" step="0.01" value={f.retenciones} onChange={set("retenciones")}
            error={error?.campo("retenciones")} />
          <InputField label="Detalle de retenciones" maxLength={250} placeholder="Ej. IUE 3 %" value={f.detalle} onChange={set("detalle")}
            requerido={Number(f.retenciones) > 0} required={Number(f.retenciones) > 0} error={error?.campo("detalle_retenciones")} />
          {haySaldo && (
            <SelectField className="span-2" label="Regularización del saldo de viáticos" requerido value={f.regularizacion}
              onChange={(e) => setF({ ...f, regularizacion: e.target.value as RegularizacionSaldo })}>
              <option value="PLANILLA">Descontar / abonar en la planilla de sueldos del mes</option>
              <option value="EFECTIVO">Se regularizó en efectivo al momento</option>
            </SelectField>
          )}
          <InputField className="span-2" label="Observaciones" maxLength={300} value={f.observaciones} onChange={set("observaciones")} />
        </form>

        <div className="hoja-resumen">
          <div className="drawer-section-title">Cálculo en vivo</div>
          {previa.isLoading && <div className="cell-sub">Calculando…</div>}
          {previa.error && <div className="alert alert-error" role="alert">{(previa.error as ApiError).message}</div>}
          {p && (
            <>
              <div className="calc-row"><span>{formatDec(p.toneladas_netas)} Tn × {formatDec(p.precio_tonelada)} {p.moneda_tarifa === "USD" ? "USD" : "Bs"}/Tn</span><strong>{formatMonto(p.subtotal_flete)}</strong></div>
              <div className="calc-row"><span>(−) Merma</span><strong>{formatMonto(p.descuento_merma)}</strong></div>
              <div className="calc-row"><span>(−) Retenciones</span><strong>{formatMonto(p.retenciones)}</strong></div>
              <div className="calc-row total"><span>Flete neto a cobrar</span><strong>{formatMonto(p.total_flete_neto)}</strong></div>
              <div className="calc-row"><span>Fondos entregados al chofer</span><strong>{formatMonto(p.total_fondos_entregados)}</strong></div>
              <div className="calc-row"><span>Gastos rendidos en ruta</span><strong>{formatMonto(p.total_gastos_rendidos)}</strong></div>
              <div className="calc-row"><span>{p.saldo_conductor > 0 ? "El chofer devuelve" : p.saldo_conductor < 0 ? "La empresa reembolsa" : "Saldo de viáticos"}</span>
                <strong>{formatMonto(Math.abs(p.saldo_conductor))}</strong></div>
              <div className="calc-row"><span>Comisión del chofer</span><strong>{formatMonto(p.comision_conductor)}</strong></div>
              <div className={`calc-row total ${p.utilidad_viaje < 0 ? "txt-red" : ""}`}><span>Utilidad del viaje ({formatDec(p.margen_porcentaje)} %)</span>
                <strong>{formatMonto(p.utilidad_viaje)}</strong></div>
              {p.margen_bajo && <div className="alert alert-warning">Margen por debajo del mínimo configurado.</div>}
            </>
          )}
        </div>
      </div>
      {error && !error.errors.length && <div className="alert alert-error" role="alert">{error.message}</div>}
    </Modal>
  );
}
