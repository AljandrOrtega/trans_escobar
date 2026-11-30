import { useEffect, useMemo, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import type { TipoMantenimiento } from "../../api/types";
import { InputField, SelectField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../components/ui/Toast";
import { useAlertasMantenimiento, useCrearOrdenTrabajo, useVehiculos } from "../../hooks/useFlota";
import { formatDec, hoyISO } from "../../utils/format";

interface Props {
  abierto: boolean;
  vehiculoId?: number; // preseleccionado desde "Detalle de mantenimiento"
  onCerrar: () => void;
}

/** UC-20 "Nueva Intervención de Taller": registra el servicio ejecutado, sus costos y libera la unidad (incluye UC-24). */
export function IntervencionModal({ abierto, vehiculoId, onCerrar }: Props) {
  const toast = useToast();
  const crear = useCrearOrdenTrabajo();
  const alertas = useAlertasMantenimiento().data ?? [];
  const taller = useVehiculos({ estado: "EN_TALLER", page_size: 200 }).data?.items ?? [];
  const pendientes = useVehiculos({ estado: "MANTENIMIENTO_PENDIENTE", page_size: 200 }).data?.items ?? [];
  const [f, setF] = useState({ vehiculo: "", tipo: "PREVENTIVO" as TipoMantenimiento, taller: "", descripcion: "", repuestos: "", mano: "" });
  const [reiniciar, setReiniciar] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);

  // Solo tractocamiones con alertas preventivas o en estado "En Taller" / mantenimiento pendiente
  const unidades = useMemo(() => {
    const m = new Map<number, string>();
    for (const a of alertas) {
      if (a.estado === "EN_VIAJE") continue;
      m.set(a.vehiculo_id, `${a.placa} · ${[a.marca, a.modelo].filter(Boolean).join(" ")} · Alerta ${a.nivel === "VENCIDO" ? "preventiva" : "próxima"}`);
    }
    for (const v of [...taller, ...pendientes]) if (!m.has(v.id)) m.set(v.id, `${v.placa} · ${[v.marca, v.modelo].filter(Boolean).join(" ")} · En Taller`);
    return [...m.entries()];
  }, [alertas, taller, pendientes]);

  useEffect(() => {
    if (abierto) {
      setF({ vehiculo: vehiculoId ? String(vehiculoId) : "", tipo: "PREVENTIVO", taller: "", descripcion: "", repuestos: "", mano: "" });
      setReiniciar(true);
      setError(null);
    }
  }, [abierto, vehiculoId]);

  const total = (Number(f.repuestos) || 0) + (Number(f.mano) || 0);
  const alerta = alertas.find((a) => String(a.vehiculo_id) === f.vehiculo);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    const hoy = hoyISO();
    try {
      const ot = await crear.mutateAsync({
        vehiculo_id: Number(f.vehiculo), tipo: f.tipo, taller_proveedor: f.taller, descripcion: f.descripcion, fecha_ingreso: hoy,
        cierre: {
          fecha_salida: hoy, costo_repuestos: Number(f.repuestos), costo_mano_obra: Number(f.mano), descripcion: f.descripcion,
          // UC-24: los componentes con ciclo cumplido vuelven a 0 km
          componentes: reiniciar && alerta ? alerta.componentes.map((c) => ({ componente_id: c.componente_id, accion: "SUSTITUCION" as const })) : [],
        },
      });
      toast(`Intervención ${ot.codigo} registrada; ${ot.vehiculo_placa} liberada`);
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <Modal abierto={abierto} onCerrar={onCerrar} ancho="69.375rem" eyebrow="Registro técnico y financiero"
      titulo="Nueva Intervención de Taller" subtitulo="Registre el trabajo realizado, sus costos y la liberación operativa de la unidad."
      pie={
        <>
          <span className="spacer" />
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-ot" className="btn btn-primary" disabled={crear.isPending}>
            {crear.isPending ? "Guardando…" : "Guardar y Liberar Unidad"}
          </button>
        </>
      }>
      <form id="form-ot" className="form-grid" onSubmit={guardar}>
        <div className="span-2">
          <SelectField label="Unidad a intervenir" requerido value={f.vehiculo} onChange={set("vehiculo")}>
            <option value="">Seleccione una unidad</option>
            {unidades.map(([id, t]) => <option key={id} value={id}>{t}</option>)}
          </SelectField>
          <span className="field-hint muted">Solo se muestran tractocamiones con alertas preventivas o estado “En Taller”.</span>
        </div>
        <SelectField label="Tipo de Mantenimiento" requerido value={f.tipo} onChange={(e) => setF({ ...f, tipo: e.target.value as TipoMantenimiento })}>
          <option value="PREVENTIVO">Preventivo</option>
          <option value="CORRECTIVO">Correctivo</option>
        </SelectField>
        <InputField label="Taller o proveedor externo" requerido placeholder="Ej. Volvo Trucks Santa Cruz" value={f.taller} onChange={set("taller")}
          error={error?.campo("taller_proveedor")} />
        <div className="field span-2">
          <label className="field-label" htmlFor="ot-desc"><span>Descripción de la falla o trabajo realizado<span className="req"> *</span></span></label>
          <textarea id="ot-desc" className="input textarea" required minLength={3} value={f.descripcion} onChange={set("descripcion")}
            placeholder="Describa el diagnóstico, los componentes sustituidos y el trabajo mecánico realizado..." />
        </div>
        <InputField label="Costo de repuestos (Bs.)" requerido type="number" min="0" step="0.01" placeholder="0.00" value={f.repuestos} onChange={set("repuestos")} />
        <InputField label="Costo de mano de obra (Bs.)" requerido type="number" min="0" step="0.01" placeholder="0.00" value={f.mano} onChange={set("mano")} />
        <div className="cost-total span-2">
          <div><small>Costo total de la intervención</small><strong>{formatDec(total)} Bs.</strong></div>
          <span>Repuestos + mano de obra</span>
        </div>
        <label className="toggle-box span-2">
          <input type="checkbox" checked={reiniciar} onChange={(e) => setReiniciar(e.target.checked)} />
          <span className="toggle" />
          <span>
            <strong>Reiniciar a cero (0) el contador de kilometraje de los repuestos sustituidos para nuevas alertas</strong>
            <small>{alerta ? `Se reiniciarán: ${alerta.componentes.map((c) => c.componente).join(", ")}.` : "Esta opción actualiza automáticamente el ciclo preventivo de los componentes registrados."}</small>
          </span>
        </label>
        <div className="rule-box span-2">
          <strong>Reglas de negocio</strong>
          Al finalizar la intervención, los gastos se acumulan y la unidad sale del estado “En Taller” para volver a “Disponible”.
        </div>
        {error && !error.errors.length && <div className="alert alert-error span-2" role="alert">{error.message}</div>}
      </form>
    </Modal>
  );
}
