import { useState } from "react";
import { ArrowRight, LayoutGrid, Truck, UsersRound } from "lucide-react";
import type { Viaje } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { Kpi } from "../components/ui/Kpi";
import { GranoPill } from "../components/ui/Pills";
import { ConfirmModal } from "../components/ui/ConfirmModal";
import { useToast } from "../components/ui/Toast";
import { useAnularViaje, useViajesEnCurso } from "../hooks/useViajes";
import { formatFechaCorta, formatMontoEntero } from "../utils/format";
import { ProgramarViajeModal } from "./viajes/ProgramarViajeModal";
import { ReasignarModal } from "./viajes/ReasignarModal";

const COLUMNAS = [
  { estado: "PROGRAMADO", titulo: "Programado", clase: "" },
  { estado: "EN_TRANSITO", titulo: "En tránsito a silos", clase: "kb-navy" },
  { estado: "CARGA_ENTREGADA", titulo: "En destino", clase: "kb-green" },
] as const;

/** UC-06 Programación de viajes y asignación de viáticos (tablero RU-ADM-08). */
export function ViajesPage() {
  const { puede } = useAuth();
  const { data, isLoading, error } = useViajesEnCurso();
  const [programar, setProgramar] = useState(false);
  const [reasignar, setReasignar] = useState<Viaje | null>(null);
  const [anular, setAnular] = useState<Viaje | null>(null);
  const anularViaje = useAnularViaje();
  const toast = useToast();
  const editable = puede(P.VIAJES);
  const n = (e: string) => data?.[e]?.length;

  return (
    <>
      <PageHeader
        ruta="Operaciones / Despachos de flota"
        titulo="Programación de Viajes y Asignación de Viáticos"
        descripcion="Creación de orden de despacho, selección de recursos y autorización de fondos de ruta"
        salir="corto"
        acciones={editable && <button className="btn btn-primary" onClick={() => setProgramar(true)}>+ Nuevo Despacho / Programar Viaje</button>}
      />
      <div className="page-body">
        <div className="kpi-grid kpi-grid-3">
          <Kpi tile icono={<LayoutGrid />} label="Viajes programados" valor={n("PROGRAMADO")} sub="Con salida y recursos asignados" />
          <Kpi color="var(--primary)" tint="#eff6ff" label="En tránsito a silos" valor={n("EN_TRANSITO")} sub="Unidades actualmente en ruta" />
          <Kpi color="var(--green)" tint="#f0fdf4" label="En destino" valor={n("CARGA_ENTREGADA")} sub="Esperando recepción o descarga" />
        </div>

        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><LayoutGrid /></div>
              <div>
                <h2 className="card-title">Planilla de Viajes en Tránsito</h2>
                <p className="card-sub">Seguimiento operativo por estado de ruta</p>
              </div>
            </div>
            <span className="live-pill">Actualización operativa en tiempo real</span>
          </div>
          {error && <div className="table-empty" role="alert">{error.message}</div>}
          {isLoading && <div className="table-empty">Cargando viajes…</div>}
          {data && (
            <div className="kanban">
              {COLUMNAS.map((col) => (
                <div key={col.estado} className={`kb-col ${col.clase}`}>
                  <div className="kb-head">
                    <span className="kb-title">{col.titulo}</span>
                    <span className="kb-count">{data[col.estado]?.length ?? 0}</span>
                  </div>
                  {(data[col.estado] ?? []).map((v) => (
                    <TarjetaViaje key={v.id} v={v} onReasignar={editable && col.estado === "PROGRAMADO" ? () => setReasignar(v) : undefined}
                      onAnular={editable && col.estado === "PROGRAMADO" ? () => setAnular(v) : undefined} />
                  ))}
                  {!data[col.estado]?.length && <div className="kb-empty">Sin viajes</div>}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Se montan solo al abrirse: así la pantalla no pide clientes, choferes y unidades que no muestra */}
      {editable && programar && <ProgramarViajeModal abierto onCerrar={() => setProgramar(false)} />}
      {editable && reasignar && <ReasignarModal viaje={reasignar} onCerrar={() => setReasignar(null)} />}
      <ConfirmModal abierto={!!anular} onCerrar={() => setAnular(null)} titulo="Anular orden de despacho" textoConfirmar="Anular viaje"
        pedirMotivo="Motivo de la anulación" peligro
        onConfirmar={async (motivo) => { await anularViaje.mutateAsync({ id: anular!.id, motivo }); toast(`Orden ${anular!.codigo} anulada`); }}>
        La orden <strong>{anular?.codigo}</strong> ({anular?.cliente_razon_social}) quedará anulada y la unidad y el chofer volverán a estar
        disponibles. Solo se pueden anular viajes que aún no iniciaron ruta.
      </ConfirmModal>
    </>
  );
}

function TarjetaViaje({ v, onReasignar, onAnular }: { v: Viaje; onReasignar?: () => void; onAnular?: () => void }) {
  return (
    <article className="kb-card">
      <div className="kb-card-top">
        <span className="kb-code">{v.codigo}</span>
        <span className="kb-date">{formatFechaCorta(v.fecha_salida_programada)}</span>
      </div>
      <div className="kb-client">{v.cliente_razon_social}</div>
      <GranoPill nombre={v.producto_nombre} />
      <div className="kb-route">
        <div><small>Origen</small><strong>{v.origen}</strong></div>
        <ArrowRight />
        <div><small>Destino</small><strong>{v.destino}</strong></div>
      </div>
      <div className="kb-res">
        <div className="kb-res-item"><Truck /><div><strong>{v.tractocamion_placa}</strong><small>{v.semirremolque_placa ? `+ ${v.semirremolque_placa}` : "Unidad del viaje"}</small></div></div>
        <div className="kb-res-item"><UsersRound /><div><strong>{v.conductor_nombre}</strong><small>Chofer asignado</small></div></div>
      </div>
      <div className="kb-foot">
        <div><small>Fondos aprobados</small><strong>{formatMontoEntero(v.total_fondos)}</strong></div>
        {(onReasignar || onAnular) && (
          <div className="kb-acciones">
            {onReasignar && <button className="btn btn-soft kb-btn" onClick={onReasignar}>Reasignar unidad o chofer</button>}
            {onAnular && <button className="btn btn-soft kb-btn" onClick={onAnular}>Anular</button>}
          </div>
        )}
      </div>
    </article>
  );
}
