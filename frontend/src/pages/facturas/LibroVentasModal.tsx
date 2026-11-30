import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import { reportesApi } from "../../api/endpoints";
import { InputField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { hoyISO } from "../../utils/format";

interface Props {
  abierto: boolean;
  onCerrar: () => void;
}

const inicioDeMes = () => `${hoyISO().slice(0, 8)}01`;

/** UC-16 flujo alternativo A: exportación masiva del libro de ventas del periodo en Excel. */
export function LibroVentasModal({ abierto, onCerrar }: Props) {
  const [r, setR] = useState({ desde: inicioDeMes(), hasta: hoyISO() });
  const [error, setError] = useState<ApiError | null>(null);
  const [ocupado, setOcupado] = useState(false);

  useEffect(() => {
    if (abierto) setError(null);
  }, [abierto]);

  async function exportar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setOcupado(true);
    try {
      await reportesApi.exportar("libro-ventas", "xlsx", r);
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    } finally {
      setOcupado(false);
    }
  }

  return (
    <Modal abierto={abierto} onCerrar={onCerrar} ancho="36rem" eyebrow="Reportes contables" titulo="Exportar Libro de Ventas"
      subtitulo="Compila todas las facturas del periodo en un archivo Excel para auditoría."
      pie={
        <>
          <span className="spacer" />
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-libro" className="btn btn-primary" disabled={ocupado || !r.desde || !r.hasta || r.desde > r.hasta}>
            {ocupado ? "Generando…" : "Exportar Libro de Ventas en Excel"}
          </button>
        </>
      }>
      <form id="form-libro" className="form-grid" onSubmit={exportar}>
        <InputField label="Desde" requerido type="date" required value={r.desde} max={r.hasta}
          onChange={(e) => setR({ ...r, desde: e.target.value })} />
        <InputField label="Hasta" requerido type="date" required value={r.hasta} min={r.desde}
          onChange={(e) => setR({ ...r, hasta: e.target.value })} />
      </form>
      {error && <div className="alert alert-error" role="alert">{error.message}</div>}
    </Modal>
  );
}
