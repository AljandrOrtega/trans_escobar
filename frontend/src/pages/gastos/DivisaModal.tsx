import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../components/ui/Toast";
import { useRegistrarTipoCambio, useTipoCambioVigente } from "../../hooks/useComercial";

/** UC-13 "Configurar Divisa": nuevo tipo de cambio oficial USD → Bs (rige desde hoy; conserva el historial). */
export function DivisaModal({ abierto, onCerrar }: { abierto: boolean; onCerrar: () => void }) {
  const toast = useToast();
  const vigente = useTipoCambioVigente("USD").data;
  const registrar = useRegistrarTipoCambio();
  const [valor, setValor] = useState("");
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    if (abierto) {
      setValor(vigente ? String(vigente.valor) : "");
      setError(null);
    }
  }, [abierto, vigente]);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await registrar.mutateAsync({ moneda: "USD", valor: Number(valor) });
      toast(`Tipo de cambio actualizado: 1 USD = ${valor} Bs`);
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  return (
    <Modal abierto={abierto} onCerrar={onCerrar} ancho="36.5rem" eyebrow="Parámetro cambiario del sistema"
      titulo="Configurar Divisa" subtitulo="Ingrese el valor actual del dólar estadounidense (USD) en bolivianos (Bs) para la conversión de gastos de ruta.">
      <form className="divisa-form" onSubmit={guardar}>
        <label className="field-label" htmlFor="tc-valor"><span>Valor actual del dólar (1 USD en Bs)<span className="req"> *</span></span></label>
        <div className="big-input">
          <input id="tc-valor" type="number" step="0.0001" min="0.0001" required value={valor} onChange={(e) => setValor(e.target.value)} autoFocus />
          <span>Bs</span>
        </div>
        {error && <div className="alert alert-error" role="alert">{error.campo("valor") ?? error.message}</div>}
        <div className="modal-actions">
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button className="btn btn-primary" disabled={registrar.isPending}>{registrar.isPending ? "Guardando…" : "Actualizar Tipo de Cambio"}</button>
        </div>
      </form>
    </Modal>
  );
}
