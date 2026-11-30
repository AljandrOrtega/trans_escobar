import { useEffect, useState, type FormEvent } from "react";
import { ArrowRight, CircleCheck, Info, Truck } from "lucide-react";
import { ApiError } from "../../api/client";
import type { TipoLectura } from "../../api/types";
import { PageHeader } from "../../components/PageHeader";
import { useToast } from "../../components/ui/Toast";
import { useMiViajeActivo, useRegistrarLectura } from "../../hooks/useViajes";
import { formatKm } from "../../utils/format";
import { EstadoChofer } from "./EstadoChofer";

/** UC-17 Control de odómetro (incluye UC-09): lectura al iniciar la ruta y al llegar al destino. */
export function OdometroPage() {
  const toast = useToast();
  const { data: v, isLoading } = useMiViajeActivo();
  const registrar = useRegistrarLectura();
  const [tipo, setTipo] = useState<TipoLectura>("INICIO");
  const [lectura, setLectura] = useState("");
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    if (v) setTipo(v.estado === "PROGRAMADO" ? "INICIO" : "FIN");
  }, [v?.estado]); // eslint-disable-line react-hooks/exhaustive-deps

  const anterior = v?.odometro_actual_tracto ?? v?.odometro_inicial ?? null;
  const finRegistrado = v?.odometro_final != null;
  const habilitado = !!v && (tipo === "INICIO" ? v.estado === "PROGRAMADO" : v.estado === "EN_TRANSITO" && !finRegistrado);
  const bajo = !!lectura && anterior != null && Number(lectura) < anterior;

  async function enviar(e: FormEvent) {
    e.preventDefault();
    if (!v) return;
    setError(null);
    try {
      const r = await registrar.mutateAsync({ id: v.id, data: { tipo, lectura: Number(lectura) } });
      toast(r.detail || "Lectura registrada");
      if (r.alerta_mantenimiento) toast("La unidad alcanzó su ciclo de mantenimiento", "error");
      setLectura("");
    } catch (err) {
      setError(err as ApiError);
    }
  }

  return (
    <>
      <PageHeader ruta="Registro operativo de unidad" titulo="Control de Odómetro"
        descripcion="Registre la lectura del vehículo al inicio de ruta o al finalizar un tramo." salir={false} lateral={<EstadoChofer viaje={v} />} />
      <div className="page-body chofer-body">
        {!isLoading && !v && (
          <div className="card empty-state"><strong>No tiene un viaje activo</strong>El registro de odómetro se habilita cuando tenga una orden de despacho asignada.</div>
        )}
        {v && (
          <>
            <section className="card viaje-activo">
              <div className="va-head"><span className="va-live">Viaje activo en curso</span><span className="va-code">{v.codigo}</span></div>
              <div className="va-body">
                <div className="icon-tile"><Truck /></div>
                <div className="va-cell"><small>Placa</small><strong>{v.tractocamion_placa}</strong></div>
                <div className="va-cell va-sep"><small>Origen</small><strong>{v.origen}</strong></div>
                <ArrowRight className="va-arrow" />
                <div className="va-cell"><small>Destino</small><strong>{v.destino}</strong></div>
              </div>
            </section>

            <form className="card lectura-card" onSubmit={enviar}>
              <div className="lectura-head">
                <div><small className="eyebrow">Registro de lectura</small><h2>Cuentakilómetros (Km)</h2></div>
                <span>Ingrese el valor exacto mostrado en el tablero de la unidad.</span>
              </div>
              <div className="field-label">Momento del registro</div>
              <div className="segmented">
                {([["INICIO", "01", "Inicio de Ruta"], ["FIN", "02", "Fin de Tramo"]] as const).map(([t, n, txt]) => (
                  <button key={t} type="button" className={tipo === t ? "active" : ""} onClick={() => { setTipo(t); setError(null); }}>
                    <span>{n}</span>{txt}
                  </button>
                ))}
              </div>
              <label className="field-label" htmlFor="km">Cuentakilómetros (Km)</label>
              <div className="km-row">
                <div className={`km-input ${bajo ? "bad" : ""}`}>
                  <input id="km" type="number" min="0" inputMode="numeric" required disabled={!habilitado} value={lectura}
                    onChange={(e) => setLectura(e.target.value)} placeholder={anterior != null ? String(anterior) : "0"} />
                  <span>Km</span>
                </div>
                <div className="ref-box">
                  <Info />
                  <div><small>Registro de referencia</small><strong>Lectura anterior: {formatKm(anterior)}</strong><span>El nuevo valor debe ser igual o superior.</span></div>
                </div>
              </div>
              {!habilitado && (
                <div className="alert alert-info">
                  {tipo === "INICIO" ? "La ruta ya fue iniciada; registre la lectura de fin de tramo al llegar al destino."
                    : finRegistrado ? `Lectura final registrada (${formatKm(v.odometro_final)}). El contador registrará la boleta de descarga.`
                    : "Primero registre la lectura de inicio de ruta."}
                </div>
              )}
              {(error || bajo) && (
                <div className="alert alert-error" role="alert">
                  {error?.message ?? "Error: la lectura no puede ser inferior al registro anterior de la unidad."}
                </div>
              )}
              <button className="btn btn-success btn-block btn-xl" disabled={!habilitado || !lectura || bajo || registrar.isPending}>
                <CircleCheck />{registrar.isPending ? "Enviando…" : "Confirmar y Enviar Datos"}
              </button>
            </form>
          </>
        )}
      </div>
    </>
  );
}
