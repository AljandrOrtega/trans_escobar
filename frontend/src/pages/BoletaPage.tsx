import { useEffect, useMemo, useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { AlertTriangle, CircleCheck, CircleX, ReceiptText, X } from "lucide-react";
import { ApiError } from "../api/client";
import { divisasApi, periodosApi, tarifasApi } from "../api/endpoints";
import { PageHeader } from "../components/PageHeader";
import { InputField, SelectField } from "../components/ui/Field";
import { useRegistrarBoleta, useViaje, useViajes } from "../hooks/useViajes";
import { formatDec, formatKm, hoyISO } from "../utils/format";

const VACIO = { numero: "", fecha: "", bruto: "", tara: "", odometro: "", merma: "0" };
const n = (v: string) => Number(String(v).replace(",", ".")) || 0;

/** UC-07 Registro de boleta final de descarga (incluye UC-08 fecha, UC-09 odómetro y UC-12 subtotal). */
export function BoletaPage() {
  const [params, setParams] = useSearchParams();
  const viajeId = Number(params.get("viaje")) || undefined;
  const pendientes = useViajes({ estado: ["EN_TRANSITO", "CARGA_ENTREGADA"], page_size: 200 }).data?.items ?? [];
  const viaje = useViaje(viajeId).data;
  const registrar = useRegistrarBoleta();
  const [f, setF] = useState(VACIO);
  const [error, setError] = useState<ApiError | null>(null);
  const [exito, setExito] = useState<string | null>(null);

  // Sin viaje en la URL se propone el primero pendiente de boleta
  useEffect(() => {
    if (!viajeId && !exito && pendientes.length) setParams({ viaje: String(pendientes[0].id) }, { replace: true });
  }, [viajeId, pendientes, exito, setParams]);

  useEffect(() => {
    setF({ ...VACIO, fecha: hoyISO(), odometro: viaje?.odometro_final ? String(viaje.odometro_final) : "" });
    setError(null);
  }, [viajeId, viaje?.odometro_final]);

  // UC-12: tarifa vigente del cliente para el grano y la ruta del viaje
  const tarifa = useQuery({
    queryKey: ["tarifas", "resolver", viaje?.cliente_id, viaje?.producto_id, viaje?.ruta_id, f.fecha],
    queryFn: () => tarifasApi.resolver(viaje!.cliente_id, viaje!.producto_id, viaje!.ruta_id, f.fecha || undefined),
    enabled: !!viaje, retry: false,
  });
  const tc = useQuery({ queryKey: ["divisas", "USD"], queryFn: () => divisasApi.vigente("USD"), enabled: tarifa.data?.moneda === "USD" });
  // UC-08: la fecha se valida apenas se ingresa, antes de guardar
  const validacion = useQuery({ queryKey: ["periodos", "validar", f.fecha], queryFn: () => periodosApi.validarFecha(f.fecha), enabled: !!f.fecha });

  const precio = tarifa.data ? tarifa.data.precio_tonelada * (tarifa.data.moneda === "USD" ? (tc.data?.valor ?? 0) : 1) : 0;
  const neto = Math.max(n(f.bruto) - n(f.tara), 0);
  const subtotal = useMemo(() => Math.round(neto * precio * 100) / 100, [neto, precio]);
  const aLiquidar = Math.max(subtotal - n(f.merma), 0);
  const lecturaAnterior = viaje ? (viaje.odometro_final ?? viaje.odometro_actual_tracto ?? viaje.odometro_inicial) : null;
  const odometroBajo = !!f.odometro && !viaje?.odometro_final && n(f.odometro) < (viaje?.odometro_actual_tracto ?? 0);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    if (!viaje) return;
    setError(null);
    try {
      await registrar.mutateAsync({ id: viaje.id, data: {
        numero_boleta: f.numero, fecha_emision: f.fecha, peso_bruto_kg: Math.round(n(f.bruto) * 1000 * 100) / 100,
        tara_kg: Math.round(n(f.tara) * 1000 * 100) / 100, odometro_final: f.odometro ? n(f.odometro) : null,
        descuento_merma: n(f.merma),
      } });
      setExito(`Boleta ${f.numero} guardada con ${formatDec(neto)} Tn netas. Subtotal de ${formatDec(aLiquidar)} Bs enviado a liquidación.`);
      setParams({});
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const set = (k: keyof typeof VACIO) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const errFecha = error?.code === "RN-05" ? error.message : validacion.data && !validacion.data.valida ? validacion.data.motivo : null;
  const errOdometro = error?.code === "ODOMETRO_INVALIDO" || error?.code === "ODOMETRO_REQUERIDO" ? error.message
    : odometroBajo ? "El odómetro ingresado es inferior a la lectura anterior registrada en el camión. Corrija el valor" : null;
  const otroError = error && !["RN-05", "ODOMETRO_INVALIDO", "ODOMETRO_REQUERIDO"].includes(error.code) ? error.message : null;

  return (
    <>
      <PageHeader
        ruta="Contabilidad / Boletas de descarga"
        titulo="Registro de Boleta Final de Descarga"
        descripcion="Captura digital de boleta física, validación de fechas, actualización de odómetro y cálculo de subtotal"
        salir="corto"
        acciones={<Link className="btn btn-light" to="/planilla-viajes">Volver a la lista</Link>}
      />
      <div className="page-body">
        {exito && (
          <div className="banner-ok" role="status">
            <CircleCheck />
            <div><strong>Boleta registrada y enviada</strong><span>{exito}</span></div>
            <button onClick={() => setExito(null)} aria-label="Cerrar"><X /></button>
          </div>
        )}
        <form className="card" onSubmit={guardar}>
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><ReceiptText /></div>
              <div>
                <h2 className="card-title">Datos de la boleta de descarga</h2>
                <p className="card-sub">Validación de fechas, pesos y odómetro</p>
              </div>
            </div>
            <span className="badge-count">Paso final antes de liquidación</span>
          </div>

          {errFecha && (
            <div className="inline-alert inline-red" role="alert">
              <CircleX /><span>Error de validación: {errFecha}. Guardado bloqueado</span>
            </div>
          )}
          {errOdometro && (
            <div className="inline-alert inline-amber" role="alert">
              <AlertTriangle /><span>Error: {errOdometro}</span>
            </div>
          )}

          <div className="boleta-grid">
            <div className="boleta-col">
              <div className="step-title"><span className="step-num lg">01</span><div>Datos Operativos y Balanza<small>Identificación, pesaje y odómetro final</small></div></div>
              <SelectField label="Viaje en Tránsito a Liquidar" requerido value={viajeId ?? ""}
                onChange={(e) => { setExito(null); setParams(e.target.value ? { viaje: e.target.value } : {}); }}>
                <option value="">Seleccione un viaje en tránsito o en destino</option>
                {pendientes.map((v) => (
                  <option key={v.id} value={v.id}>{v.codigo} · {v.cliente_razon_social} · {v.origen} → {v.destino}</option>
                ))}
              </SelectField>
              <div className="info-tiles">
                <div><small>Unidad</small><strong>{viaje?.tractocamion_placa ?? "—"}</strong></div>
                <div><small>Conductor</small><strong>{viaje?.conductor_nombre ?? "—"}</strong></div>
                <div><small>Lectura anterior</small><strong>{formatKm(lecturaAnterior)}</strong></div>
              </div>
              <div className="grid-2">
                <InputField label="Número de Boleta Física" requerido placeholder="Ej. BOL-98451" value={f.numero} onChange={set("numero")}
                  error={error?.campo("numero_boleta")} />
                <InputField label="Fecha de Emisión" requerido type="date" value={f.fecha} onChange={set("fecha")} />
                <InputField label="Peso Bruto (Tn)" requerido type="number" step="0.01" min="0" placeholder="0.00" value={f.bruto} onChange={set("bruto")} />
                <InputField label="Tara (Tn)" requerido type="number" step="0.01" min="0" placeholder="0.00" value={f.tara} onChange={set("tara")}
                  error={error?.campo("tara_kg") ?? (n(f.tara) > 0 && n(f.tara) >= n(f.bruto) ? "La tara debe ser menor que el peso bruto" : undefined)} />
                <div className="field">
                  <label className="field-label">Peso Neto Calculado (Tn)</label>
                  <div className="input input-calc">{formatDec(neto)}</div>
                  <span className="field-hint">Peso Bruto - Tara</span>
                </div>
                <InputField label="Odómetro Final de Llegada (Km)" requerido={!viaje?.odometro_final} type="number" min="0"
                  placeholder={lecturaAnterior != null ? `Mayor o igual a ${lecturaAnterior}` : "Lectura del tablero"}
                  value={f.odometro} onChange={set("odometro")} disabled={!!viaje?.odometro_final} />
              </div>
            </div>

            <div className="boleta-col boleta-calc">
              <div className="step-title"><span className="step-num lg dark">02</span><div>Cálculo Financiero Automático<small>Subtotal previo a liquidación</small></div></div>
              <div className="tarifa-box">
                <small>Tarifa parametrizada del cliente</small>
                {tarifa.data ? (
                  <><strong>{formatDec(tarifa.data.precio_tonelada)} <span>{tarifa.data.moneda === "USD" ? "USD" : "Bs"}/Tn</span></strong><em>{viaje?.cliente_razon_social}</em></>
                ) : (
                  <em>{!viaje ? "Seleccione un viaje" : tarifa.isLoading ? "Buscando tarifa…" : "Sin tarifa vigente para este grano y ruta"}</em>
                )}
              </div>
              <div className="calc-row"><span>Peso Neto</span><strong>{formatDec(neto)} Tn</strong></div>
              <div className="calc-row"><span>Tarifa contractual</span><strong>× {formatDec(precio)} Bs</strong></div>
              <div className="subtotal-box">
                <strong>Subtotal Bruto de Flete</strong>
                <small>Calculado automático</small>
                <span>{formatDec(subtotal)} Bs</span>
              </div>
              <InputField label="Descuento por Merma o Penalización del Cliente" type="number" min="0" step="0.01" value={f.merma} onChange={set("merma")} />
              <div className="aliquidar"><span>Subtotal a pasar a liquidación</span><strong>{formatDec(aLiquidar)} Bs</strong></div>
            </div>
          </div>

          {otroError && <div className="inline-alert inline-red" role="alert"><CircleX /><span>{otroError}</span></div>}
          <div className="boleta-foot">
            <span className="ok-note"><CircleCheck />Los cálculos se actualizan en tiempo real con cada lectura.</span>
            <button className="btn btn-primary" disabled={!viaje || registrar.isPending || !!errFecha || odometroBajo}>
              {registrar.isPending ? "Guardando…" : "Guardar Boleta y Pasar a Liquidación"}
            </button>
          </div>
        </form>
      </div>
    </>
  );
}
