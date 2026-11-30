import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import type { PlanillaDetalle } from "../../api/types";
import { InputField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../components/ui/Toast";
import { useAjustarPlanilla } from "../../hooks/useFinanzas";
import { formatMonto } from "../../utils/format";

interface Props {
  planillaId: number | undefined;
  detalle: PlanillaDetalle | null; // null = cerrado
  onCerrar: () => void;
}

/** UC-15 flujo alternativo A: bonificación extraordinaria o descuento justificado de un chofer. */
export function AjusteModal({ planillaId, detalle, onCerrar }: Props) {
  const toast = useToast();
  const ajustar = useAjustarPlanilla();
  const [f, setF] = useState({ bonificaciones: "", descuentos: "", observaciones: "" });
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    setError(null);
    if (detalle) {
      setF({ bonificaciones: String(detalle.bonificaciones ?? 0), descuentos: String(detalle.descuentos ?? 0),
        observaciones: detalle.observaciones ?? "" });
    }
  }, [detalle]);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    if (!planillaId || !detalle) return;
    setError(null);
    try {
      const p = await ajustar.mutateAsync({ id: planillaId, detalleId: detalle.id, data: {
        bonificaciones: Number(f.bonificaciones || 0), descuentos: Number(f.descuentos || 0),
        observaciones: f.observaciones.trim() || null,
      } });
      const nuevo = p.detalles.find((d) => d.id === detalle.id);
      toast(`Concepto actualizado · líquido de ${detalle.conductor_nombre}: ${formatMonto(nuevo?.liquido_pagable ?? 0)}`);
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  return (
    <Modal abierto={!!detalle} onCerrar={onCerrar} ancho="40rem" eyebrow="Planilla de sueldos" titulo="Modificar Concepto"
      subtitulo={detalle ? `${detalle.conductor_nombre} · líquido actual ${formatMonto(detalle.liquido_pagable)}` : undefined}
      pie={
        <>
          <span className="spacer" />
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-ajuste" className="btn btn-primary" disabled={ajustar.isPending}>
            {ajustar.isPending ? "Recalculando…" : "Guardar y recalcular"}
          </button>
        </>
      }>
      <form id="form-ajuste" className="form-grid" onSubmit={guardar}>
        <InputField label="Bonificación extraordinaria (Bs)" type="number" min="0" step="0.01" value={f.bonificaciones}
          onChange={(e) => setF({ ...f, bonificaciones: e.target.value })} error={error?.campo("bonificaciones")} />
        <InputField label="Descuento justificado (Bs)" type="number" min="0" step="0.01" value={f.descuentos}
          onChange={(e) => setF({ ...f, descuentos: e.target.value })} error={error?.campo("descuentos")} />
        <InputField className="span-2" label="Justificación" requerido maxLength={300} required
          placeholder="Motivo de la bonificación o del descuento" value={f.observaciones}
          onChange={(e) => setF({ ...f, observaciones: e.target.value })} error={error?.campo("observaciones")} />
      </form>
      <div className="rule-box">
        <strong>Recalculo automático</strong>
        El sistema recalcula el sueldo líquido del chofer al guardar. Solo se puede modificar mientras la planilla está en borrador
        y el periodo contable sigue abierto.
      </div>
      {error && !error.errors.length && <div className="alert alert-error" role="alert">{error.message}</div>}
    </Modal>
  );
}
