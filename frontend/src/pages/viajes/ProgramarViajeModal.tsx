import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Check } from "lucide-react";
import { ApiError } from "../../api/client";
import type { ViajeCreate } from "../../api/types";
import { InputField, SelectField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useToast } from "../../components/ui/Toast";
import { useClientes, useProductos } from "../../hooks/useComercial";
import { useVehiculos } from "../../hooks/useFlota";
import { useConductores } from "../../hooks/usePersonas";
import { useCrearViaje } from "../../hooks/useViajes";
import { formatMontoEntero, hoyISO } from "../../utils/format";

const VACIO = { cliente_id: "", producto_id: "", origen: "", destino: "", fecha: "", tracto: "", conductor: "",
  viaticos: "", peajes: "", diesel: "" };

/** UC-06 "Programar viaje y asignar viáticos" (orden de despacho). */
export function ProgramarViajeModal({ abierto, onCerrar }: { abierto: boolean; onCerrar: () => void }) {
  const toast = useToast();
  const crear = useCrearViaje();
  const [f, setF] = useState(VACIO);
  const [error, setError] = useState<ApiError | null>(null);
  const clientes = useClientes({ activo: true, page_size: 200 }).data?.items ?? [];
  const productos = useProductos().data ?? [];
  // RN-01: solo unidades "Disponibles" (y sin mantenimiento pendiente) · RN-02: solo licencias vigentes y libres
  const tractos = useVehiculos({ tipo: "TRACTOCAMION", solo_disponibles: true, page_size: 200 }).data?.items ?? [];
  const volquetas = useVehiculos({ tipo: "VOLQUETA", solo_disponibles: true, page_size: 200 }).data?.items ?? [];
  const semis = useVehiculos({ tipo: "SEMIRREMOLQUE", solo_disponibles: true, page_size: 200 }).data?.items ?? [];
  const choferes = useConductores({ solo_disponibles: true, page_size: 200 }).data?.items ?? [];

  useEffect(() => {
    if (abierto) {
      setF({ ...VACIO, fecha: hoyISO() });
      setError(null);
    }
  }, [abierto]);
  // Al elegir el cliente se proponen el grano y la ruta de su tarifa vigente
  useEffect(() => {
    const c = clientes.find((x) => String(x.id) === f.cliente_id);
    const t = c?.tarifa_principal;
    if (t) setF((x) => ({ ...x, producto_id: String(t.producto_id), origen: x.origen || t.ruta_origen || "", destino: x.destino || t.ruta_destino || "" }));
  }, [f.cliente_id]); // eslint-disable-line react-hooks/exhaustive-deps

  const total = useMemo(() => [f.viaticos, f.peajes, f.diesel].reduce((a, v) => a + (Number(v) || 0), 0), [f]);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    const fondos: ViajeCreate["fondos"] = [];
    if (Number(f.viaticos) > 0) fondos.push({ concepto: "VIATICOS", monto: Number(f.viaticos), forma_entrega: "EFECTIVO" });
    if (Number(f.peajes) > 0) fondos.push({ concepto: "PEAJES", monto: Number(f.peajes), forma_entrega: "EFECTIVO" });
    if (Number(f.diesel) > 0) fondos.push({ concepto: "COMBUSTIBLE", monto: Number(f.diesel), forma_entrega: "VALE" });
    try {
      const v = await crear.mutateAsync({
        cliente_id: Number(f.cliente_id), producto_id: Number(f.producto_id), origen: f.origen, destino: f.destino,
        fecha_salida_programada: f.fecha, tractocamion_id: Number(f.tracto),
        conductor_id: Number(f.conductor), fondos,
      });
      toast(`Orden de despacho ${v.codigo} registrada`);
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const set = (k: keyof typeof VACIO) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <Modal abierto={abierto} onCerrar={onCerrar} eyebrow="Nueva orden de despacho" titulo="Programar viaje y asignar viáticos"
      subtitulo="Complete la ruta, valide los recursos operativos y autorice los fondos."
      pie={
        <>
          <span className="spacer" />
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-viaje" className="btn btn-primary" disabled={crear.isPending}>
            {crear.isPending ? "Guardando…" : "Guardar Orden de Despacho"}
          </button>
        </>
      }>
      <form id="form-viaje" className="steps" onSubmit={guardar}>
        <div className="step-card">
          <div className="step-title"><span className="step-num">1</span>Datos del viaje y la ruta</div>
          <div className="grid-2">
            <SelectField label="Cliente Corporativo" requerido name="cliente_id" value={f.cliente_id} onChange={set("cliente_id")}
              error={error?.campo("cliente_id")}>
              <option value="">Seleccione un cliente</option>
              {clientes.map((c) => <option key={c.id} value={c.id}>{c.razon_social}</option>)}
            </SelectField>
            <SelectField label="Producto / Grano a transportar" requerido name="producto_id" value={f.producto_id} onChange={set("producto_id")}>
              <option value="">Seleccione un grano</option>
              {productos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
            </SelectField>
            <InputField label="Origen" requerido name="origen" placeholder="Punto de carga" value={f.origen} onChange={set("origen")}
              error={error?.campo("origen")} />
            <InputField label="Destino" requerido name="destino" placeholder="Punto de entrega" value={f.destino} onChange={set("destino")}
              error={error?.campo("destino")} />
            <InputField className="span-2" label="Fecha programada de salida" requerido name="fecha" type="date" value={f.fecha}
              onChange={set("fecha")} error={error?.campo("fecha_salida_programada")} />
          </div>
        </div>

        <div className="step-card">
          <div className="step-title"><span className="step-num">2</span>Selección de recursos con validación en tiempo real</div>
          <div className="rule-chips">
            <span className="rule-chip"><Check strokeWidth={3} />Solo unidades “Disponible”</span>
            <span className="rule-chip"><Check strokeWidth={3} />Licencia profesional vigente</span>
          </div>
          <div className="grid-2">
            {/* Un viaje lleva una sola unidad: tractocamión (o volqueta) o semirremolque, nunca ambos */}
            <SelectField label="Unidad vehicular disponible" requerido name="tracto" value={f.tracto} onChange={set("tracto")}
              error={error?.code === "UNA_UNIDAD" ? error.message : undefined}>
              <option value="">{tractos.length + volquetas.length + semis.length ? "Seleccione una unidad" : "Sin unidades disponibles"}</option>
              {tractos.length + volquetas.length > 0 && (
                <optgroup label="Tractocamiones">
                  {[...tractos, ...volquetas].map((v) => (
                    <option key={v.id} value={v.id}>{v.placa} · {[v.marca, v.modelo].filter(Boolean).join(" ")}{v.tipo === "VOLQUETA" ? " (volqueta)" : ""}</option>
                  ))}
                </optgroup>
              )}
              {semis.length > 0 && (
                <optgroup label="Semirremolques">
                  {semis.map((v) => <option key={v.id} value={v.id}>{v.placa} · {[v.marca, v.modelo].filter(Boolean).join(" ")}</option>)}
                </optgroup>
              )}
            </SelectField>
            <SelectField label="Conductor habilitado" requerido name="conductor" value={f.conductor} onChange={set("conductor")}>
              <option value="">Seleccione un chofer</option>
              {choferes.map((c) => <option key={c.id} value={c.id}>{c.nombre_completo} · Licencia {c.licencia_categoria}</option>)}
            </SelectField>
          </div>
        </div>

        <div className="step-card">
          <div className="step-title"><span className="step-num">3</span>Desglose económico de ruta</div>
          <div className="grid-4">
            <InputField label="Viáticos en efectivo (Bs)" requerido name="viaticos" type="number" min="0" step="0.01" placeholder="0.00"
              value={f.viaticos} onChange={set("viaticos")} />
            <InputField label="Saldo para Peajes (Bs)" requerido name="peajes" type="number" min="0" step="0.01" placeholder="0.00"
              value={f.peajes} onChange={set("peajes")} />
            <InputField label="Vales de Combustible · Diésel (Bs)" requerido name="diesel" type="number" min="0" step="0.01" placeholder="0.00"
              value={f.diesel} onChange={set("diesel")} />
            <div className="total-box"><small>Total autorizado</small><strong>{formatMontoEntero(total)}</strong></div>
          </div>
        </div>

        {error && !error.errors.length && (
          <div className="alert alert-error" role="alert">
            
            {error.message}
          </div>
        )}
      </form>
    </Modal>
  );
}
