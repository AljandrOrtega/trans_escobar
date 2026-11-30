import { useEffect, useState } from "react";
import { Check } from "lucide-react";
import { ApiError } from "../../api/client";
import { planillasApi } from "../../api/endpoints";
import type { FormatoExport, PlanillaCompleta } from "../../api/types";
import { Modal } from "../../components/ui/Modal";
import { formatDec, formatFecha, nombreMes } from "../../utils/format";

interface Props {
  planilla: PlanillaCompleta | undefined;
  formato: FormatoExport | null; // null = cerrado
  onCerrar: () => void;
  responsable: string;
}

/** UC-16 Exportar e imprimir documento (planilla de sueldos aprobada). */
export function ExportarModal({ planilla, formato, onCerrar, responsable }: Props) {
  const [elegido, setElegido] = useState<FormatoExport>("pdf");
  const [error, setError] = useState<ApiError | null>(null);
  const [ocupado, setOcupado] = useState(false);
  useEffect(() => {
    if (formato) {
      setElegido(formato);
      setError(null);
    }
  }, [formato]);

  const periodo = planilla ? nombreMes(planilla.mes, planilla.anio) : "";
  const borrador = planilla?.estado === "BORRADOR";

  async function ejecutar(accion: "descargar" | "imprimir") {
    if (!planilla) return;
    setError(null);
    setOcupado(true);
    try {
      if (accion === "imprimir") await planillasApi.imprimir(planilla.id);
      else await planillasApi.exportar(planilla.id, elegido);
    } catch (err) {
      setError(err as ApiError);
    } finally {
      setOcupado(false);
    }
  }

  return (
    <Modal abierto={formato !== null} onCerrar={onCerrar} ancho="84.375rem" eyebrow="Planilla de sueldos"
      titulo="Exportar e Imprimir Documento" subtitulo={`Planilla Mensual de Sueldos y Viáticos · ${periodo}`}>
      <div className="export-grid">
        <div className="export-opts">
          <div className="eyebrow">Opciones de formato</div>
          <h3 className="export-h">Seleccione el archivo de salida</h3>
          <p className="card-sub">El contenido y la vista previa se ajustarán al formato elegido.</p>
          {([["pdf", "PDF", "Documento Formal en PDF", "Recomendado para auditorías y firmas, formato inalterable"],
            ["xlsx", "XLSX", "Libro / Tabla Analítica en Microsoft Excel", "Formato .xlsx para análisis manual"]] as const).map(([v, tag, t, d]) => (
            <button key={v} type="button" className={`format-opt ${elegido === v ? "active" : ""}`} onClick={() => setElegido(v)}>
              <span className={`format-tag ${v}`}>{tag}</span>
              <span className="format-text"><strong>{t}</strong><small>{d}</small></span>
              <span className="format-radio">{elegido === v && <Check strokeWidth={3} />}</span>
            </button>
          ))}
          {(borrador || error) && (
            <div className="alert alert-error" role="alert">
              {error ? error.message : "Documento no aprobado: apruebe todos los pagos de la planilla antes de exportarla."}
            </div>
          )}
          <div className="export-actions">
            <button className="btn btn-primary" disabled={borrador || ocupado} onClick={() => ejecutar("descargar")}>Descargar Archivo</button>
            <button className="btn btn-outline" disabled={borrador || ocupado} onClick={() => ejecutar("imprimir")}>Imprimir Directamente</button>
          </div>
        </div>

        <div className="export-preview">
          <div className="preview-head"><strong>Vista Previa</strong><span>{elegido === "pdf" ? "Hoja A4 · Documento formal" : "Libro Excel · Tabla analítica"}</span></div>
          <div className="sheet">
            <div className="sheet-top"><img className="sheet-logo" src="/img/logo-planilla.png" alt="Escobar Transportes" /><div><strong>TRANS. ESCOBAR</strong><small>Transporte pesado</small></div></div>
            <small className="sheet-kicker">Documento contable</small>
            <strong className="sheet-title">Planilla Mensual de Sueldos y Viáticos · {periodo}</strong>
            <small className="sheet-sub">Periodo consolidado · {borrador ? "Borrador (no exportable)" : "Documento para revisión"}</small>
            <div className="sheet-meta">
              <div><small>Fecha de emisión</small><b>{formatFecha(new Date().toISOString().slice(0, 10))}</b></div>
              <div><small>Responsable</small><b>{responsable}</b></div>
              <div><small>Estado</small><b>{borrador ? "BORRADOR" : "APROBADO"}</b></div>
            </div>
            <table className="sheet-table">
              <thead><tr><th>Detalle / Concepto</th><th>Referencia</th><th>Monto Bs.</th></tr></thead>
              <tbody>
                {(planilla?.detalles ?? []).slice(0, 6).map((d) => (
                  <tr key={d.id}><td>{d.conductor_nombre}</td><td>{d.cantidad_viajes} viajes</td><td>{formatDec(d.liquido_pagable)}</td></tr>
                ))}
              </tbody>
            </table>
            <div className="sheet-total"><span>Total documento</span><b>Bs. {formatDec(planilla?.total_liquido)}</b></div>
            <div className="sheet-signs"><span>Firma responsable</span><span>Sello de conformidad</span></div>
          </div>
        </div>
      </div>
      <div className="export-foot"><span>La descarga formal requiere validación contable previa.</span></div>
    </Modal>
  );
}
