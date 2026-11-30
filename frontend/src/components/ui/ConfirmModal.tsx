import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { ApiError } from "../../api/client";
import { Modal } from "./Modal";

interface Props {
  abierto: boolean;
  onCerrar: () => void;
  titulo: string;
  eyebrow?: string;
  /** Explicación de lo que pasará (y si es irreversible) */
  children: ReactNode;
  textoConfirmar: string;
  /** Si se indica, se pide un motivo obligatorio (mín. 3 caracteres) y se pasa a onConfirmar */
  pedirMotivo?: string;
  peligro?: boolean;
  onConfirmar: (motivo: string) => Promise<unknown>;
}

/** Confirmación para acciones irreversibles o sensibles (cerrar, anular, reabrir, pagar, eliminar). */
export function ConfirmModal({ abierto, onCerrar, titulo, eyebrow = "Confirmación", children, textoConfirmar, pedirMotivo,
  peligro, onConfirmar }: Props) {
  const [motivo, setMotivo] = useState("");
  const [error, setError] = useState<ApiError | null>(null);
  const [ocupado, setOcupado] = useState(false);

  useEffect(() => {
    if (abierto) {
      setMotivo("");
      setError(null);
    }
  }, [abierto]);

  async function confirmar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setOcupado(true);
    try {
      await onConfirmar(motivo.trim());
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    } finally {
      setOcupado(false);
    }
  }

  const faltaMotivo = !!pedirMotivo && motivo.trim().length < 3;
  return (
    <Modal abierto={abierto} onCerrar={onCerrar} ancho="36rem" eyebrow={eyebrow} titulo={titulo}
      pie={
        <>
          <span className="spacer" />
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-confirmar" className={`btn ${peligro ? "btn-danger" : "btn-primary"}`} disabled={ocupado || faltaMotivo}>
            {ocupado ? "Procesando…" : textoConfirmar}
          </button>
        </>
      }>
      <form id="form-confirmar" className="confirm-body" onSubmit={confirmar}>
        <div className="confirm-text">{children}</div>
        {pedirMotivo && (
          <div className="field">
            <label className="field-label" htmlFor="confirm-motivo">{pedirMotivo} *</label>
            <textarea id="confirm-motivo" className="input textarea" required minLength={3} maxLength={300} value={motivo}
              onChange={(e) => setMotivo(e.target.value)} />
          </div>
        )}
        {error && <div className="alert alert-error" role="alert">{error.message}</div>}
      </form>
    </Modal>
  );
}
