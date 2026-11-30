import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import type { CategoriaGasto, Gasto } from "../../api/types";
import { InputField, SelectField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../components/ui/Toast";
import { useActualizarGasto } from "../../hooks/useFinanzas";
import { hoyISO } from "../../utils/format";
import { CONCEPTOS } from "../GastosPage";

/** UC-14: corrección de un gasto registrado (mientras su mes siga abierto y el viaje no esté liquidado). */
export function EditarGastoModal({ gasto, onCerrar }: { gasto: Gasto | null; onCerrar: () => void }) {
  const toast = useToast();
  const actualizar = useActualizarGasto();
  const [f, setF] = useState({ categoria: "COMBUSTIBLE" as CategoriaGasto, monto: "", fecha: "", comprobante: "", descripcion: "" });
  const [error, setError] = useState<ApiError | null>(null);
  const usd = gasto?.moneda === "USD";

  useEffect(() => {
    setError(null);
    if (gasto) {
      setF({ categoria: gasto.categoria, monto: String(usd ? gasto.monto_original : gasto.monto), fecha: gasto.fecha,
        comprobante: gasto.numero_comprobante ?? "", descripcion: gasto.descripcion ?? "" });
    }
  }, [gasto, usd]);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    if (!gasto) return;
    setError(null);
    try {
      await actualizar.mutateAsync({ id: gasto.id, data: {
        categoria: f.categoria, monto: Number(f.monto), fecha: f.fecha,
        numero_comprobante: f.comprobante.trim() || null, descripcion: f.descripcion.trim() || null,
      } });
      toast("Gasto actualizado");
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <Modal abierto={!!gasto} onCerrar={onCerrar} ancho="44rem" eyebrow="Gastos de ruta" titulo="Editar gasto"
      subtitulo={gasto ? `${gasto.viaje_codigo ?? gasto.vehiculo_placa ?? ""} · moneda ${usd ? "USD (se reconvierte con el tipo de cambio vigente)" : "Bs"}` : undefined}
      pie={
        <>
          <span className="spacer" />
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-editar-gasto" className="btn btn-primary" disabled={actualizar.isPending}>
            {actualizar.isPending ? "Guardando…" : "Guardar cambios"}
          </button>
        </>
      }>
      <form id="form-editar-gasto" className="form-grid" onSubmit={guardar}>
        <SelectField label="Concepto" requerido value={f.categoria} onChange={(e) => setF({ ...f, categoria: e.target.value as CategoriaGasto })}>
          {CONCEPTOS.map((c) => <option key={c.valor} value={c.valor}>{c.texto}</option>)}
        </SelectField>
        <InputField label={`Monto (${usd ? "USD" : "Bs"})`} requerido type="number" min="0.01" step="0.01" required value={f.monto}
          onChange={set("monto")} error={error?.campo("monto")} />
        <InputField label="Fecha del comprobante" requerido type="date" required max={hoyISO()} value={f.fecha} onChange={set("fecha")}
          error={error?.campo("fecha")} />
        <InputField label="N° de factura o recibo" maxLength={40} value={f.comprobante} onChange={set("comprobante")}
          error={error?.campo("numero_comprobante")} />
        <InputField className="span-2" label="Descripción" maxLength={300} value={f.descripcion} onChange={set("descripcion")}
          error={error?.campo("descripcion")} />
      </form>
      {error && !error.errors.length && <div className="alert alert-error" role="alert">{error.message}</div>}
    </Modal>
  );
}
