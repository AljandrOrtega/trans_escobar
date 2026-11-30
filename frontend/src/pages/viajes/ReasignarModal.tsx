import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import type { Viaje, ViajeUpdate } from "../../api/types";
import { SelectField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../components/ui/Toast";
import { useVehiculos } from "../../hooks/useFlota";
import { useConductores } from "../../hooks/usePersonas";
import { useActualizarViaje, useViaje } from "../../hooks/useViajes";

/** UC-06 flujo alternativo A: reasignar la unidad (tractocamión o semirremolque) o el chofer antes de iniciar la ruta. */
export function ReasignarModal({ viaje, onCerrar }: { viaje: Viaje | null; onCerrar: () => void }) {
  const toast = useToast();
  const actualizar = useActualizarViaje();
  const det = useViaje(viaje?.id).data;
  const tractos = useVehiculos({ tipo: "TRACTOCAMION", solo_disponibles: true, page_size: 200 }).data?.items ?? [];
  const volquetas = useVehiculos({ tipo: "VOLQUETA", solo_disponibles: true, page_size: 200 }).data?.items ?? [];
  const semis = useVehiculos({ tipo: "SEMIRREMOLQUE", solo_disponibles: true, page_size: 200 }).data?.items ?? [];
  const choferes = useConductores({ solo_disponibles: true, page_size: 200 }).data?.items ?? [];
  const [f, setF] = useState({ unidad: "", conductor: "" });
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    setError(null);
    if (det) setF({ unidad: String(det.tractocamion_id), conductor: String(det.conductor_id) });
  }, [det]);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    if (!det) return;
    setError(null);
    // Un viaje lleva una sola unidad; si era un viaje antiguo con dos, se deja solo la elegida
    const data: ViajeUpdate = { quitar_semirremolque: !!det.semirremolque_id };
    if (Number(f.unidad) !== det.tractocamion_id) data.tractocamion_id = Number(f.unidad);
    if (Number(f.conductor) !== det.conductor_id) data.conductor_id = Number(f.conductor);
    try {
      if (Object.keys(data).length > 1 || data.quitar_semirremolque) {
        await actualizar.mutateAsync({ id: det.id, data });
        toast(`Orden ${det.codigo} reasignada`);
      }
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const otras = (lista: typeof tractos) => lista.filter((v) => v.id !== det?.tractocamion_id);
  return (
    <Modal abierto={!!viaje} onCerrar={onCerrar} ancho="50rem" eyebrow="Reasignación"
      titulo="Reasignar unidad o chofer" subtitulo={viaje ? `${viaje.codigo} · ${viaje.cliente_razon_social}` : undefined}
      pie={
        <>
          <span className="spacer" />
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-reasignar" className="btn btn-primary" disabled={actualizar.isPending || !det}>
            {actualizar.isPending ? "Guardando…" : "Guardar Reasignación"}
          </button>
        </>
      }>
      <form id="form-reasignar" className="grid-2" onSubmit={guardar}>
        <SelectField label="Unidad vehicular" requerido value={f.unidad} onChange={(e) => setF({ ...f, unidad: e.target.value })}>
          {det && <option value={det.tractocamion_id}>{det.tractocamion_placa} (actual)</option>}
          {otras([...tractos, ...volquetas]).length > 0 && (
            <optgroup label="Tractocamiones">
              {otras([...tractos, ...volquetas]).map((v) => <option key={v.id} value={v.id}>{v.placa} · {v.marca} {v.modelo}</option>)}
            </optgroup>
          )}
          {otras(semis).length > 0 && (
            <optgroup label="Semirremolques">
              {otras(semis).map((v) => <option key={v.id} value={v.id}>{v.placa} · {v.marca} {v.modelo}</option>)}
            </optgroup>
          )}
        </SelectField>
        <SelectField label="Conductor" requerido value={f.conductor} onChange={(e) => setF({ ...f, conductor: e.target.value })}>
          {det && <option value={det.conductor_id}>{det.conductor_nombre} (actual)</option>}
          {choferes.filter((c) => c.id !== det?.conductor_id).map((c) => <option key={c.id} value={c.id}>{c.nombre_completo}</option>)}
        </SelectField>
        {det?.semirremolque_id && (
          <div className="alert alert-info span-2">Este viaje tenía también el semirremolque {det.semirremolque_placa}; al guardar queda solo la unidad elegida.</div>
        )}
        {error && <div className="alert alert-error span-2" role="alert">{error.message}</div>}
      </form>
    </Modal>
  );
}
