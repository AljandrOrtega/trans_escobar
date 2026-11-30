import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import type { EstadoVehiculo, TipoVehiculo, Vehiculo } from "../../api/types";
import { Drawer } from "../../components/ui/Drawer";
import { InputField, SelectField } from "../../components/ui/Field";
import { useToast } from "../../components/ui/Toast";
import { useActualizarVehiculo, useCambiarEstadoVehiculo, useCrearVehiculo } from "../../hooks/useFlota";

interface Props {
  vehiculo: Vehiculo | null | undefined; // undefined = cerrado, null = nuevo
  onCerrar: () => void;
}

const VACIO = {
  placa: "", tipo: "TRACTOCAMION" as TipoVehiculo, marca: "", modelo: "", capacidad: "", color: "",
  odometro: "0", estado: "DISPONIBLE" as EstadoVehiculo,
};

// Estados que se pueden elegir manualmente (En viaje lo asigna el despacho, UC-06)
const ESTADOS_MANUALES: { valor: EstadoVehiculo; texto: string }[] = [
  { valor: "DISPONIBLE", texto: "Disponible" },
  { valor: "EN_TALLER", texto: "En Taller" },
  { valor: "FUERA_DE_SERVICIO", texto: "Fuera de servicio" },
];

/** UC-03 flujo principal (registrar) y flujo alternativo A (actualizar ficha / estado). */
export function VehiculoDrawer({ vehiculo, onCerrar }: Props) {
  const nuevo = vehiculo === null;
  const toast = useToast();
  const crear = useCrearVehiculo();
  const actualizar = useActualizarVehiculo();
  const cambiarEstado = useCambiarEstadoVehiculo();
  const [f, setF] = useState(VACIO);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    setError(null);
    setF(vehiculo ? {
      placa: vehiculo.placa, tipo: vehiculo.tipo, marca: vehiculo.marca ?? "", modelo: vehiculo.modelo ?? "",
      capacidad: vehiculo.capacidad_toneladas?.toString() ?? "", color: vehiculo.color ?? "",
      odometro: String(vehiculo.odometro_actual), estado: vehiculo.estado,
    } : VACIO);
  }, [vehiculo]);

  const set = (k: keyof typeof VACIO) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      if (nuevo) {
        await crear.mutateAsync({
          placa: f.placa, tipo: f.tipo, marca: f.marca, modelo: f.modelo, color: f.color,
          capacidad_toneladas: Number(f.capacidad), odometro_actual: Number(f.odometro), estado: f.estado,
        });
        toast(`Vehículo ${f.placa.toUpperCase()} registrado con éxito`);
      } else if (vehiculo) {
        await actualizar.mutateAsync({ id: vehiculo.id, data: {
          placa: f.placa, marca: f.marca, modelo: f.modelo, color: f.color, capacidad_toneladas: Number(f.capacidad),
        } });
        if (f.estado !== vehiculo.estado) {
          await cambiarEstado.mutateAsync({ id: vehiculo.id, data: { estado: f.estado, motivo: "Cambio manual desde el catálogo" } });
        }
        toast("Ficha técnica actualizada");
      }
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const placaDuplicada = error?.code === "RN-03" ? error.message : undefined;
  const pendiente = crear.isPending || actualizar.isPending || cambiarEstado.isPending;
  // En viaje / mantenimiento pendiente no se cambian a mano: se muestran como opción fija
  const estadoAutomatico = vehiculo && !ESTADOS_MANUALES.some((s) => s.valor === vehiculo.estado);

  return (
    <Drawer
      abierto={vehiculo !== undefined}
      onCerrar={onCerrar}
      eyebrow={nuevo ? "Nuevo registro" : "Edición"}
      titulo={nuevo ? "Registrar nuevo vehículo" : `Editar vehículo ${vehiculo?.placa ?? ""}`}
      subtitulo={nuevo ? "Complete la identificación y ficha técnica de la unidad." : "Actualice la ficha técnica o el estado operativo de la unidad."}
      pie={
        <>
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-vehiculo" className="btn btn-primary" disabled={pendiente}>
            {pendiente ? "Guardando…" : nuevo ? "Registrar Vehículo" : "Guardar Cambios"}
          </button>
        </>
      }
    >
      <form id="form-vehiculo" className="form-grid" onSubmit={guardar}>
        <InputField label="Número de Placa Alfanumérica" requerido name="placa" placeholder="Ej. 4582-TKR" maxLength={15}
          value={f.placa} onChange={set("placa")} error={placaDuplicada ?? error?.campo("placa")} />
        <SelectField label="Tipo de Unidad" requerido name="tipo" value={f.tipo} onChange={set("tipo")} disabled={!nuevo}>
          <option value="TRACTOCAMION">Tractocamión</option>
          <option value="SEMIRREMOLQUE">Semirremolque Granelero</option>
          <option value="VOLQUETA">Volqueta</option>
        </SelectField>
        <InputField label="Marca" requerido name="marca" placeholder="Ej. Volvo" value={f.marca} onChange={set("marca")}
          error={error?.campo("marca")} />
        <InputField label="Modelo" requerido name="modelo" placeholder="Ej. FH16" value={f.modelo} onChange={set("modelo")}
          error={error?.campo("modelo")} />
        <InputField label="Capacidad de Carga (Toneladas)" requerido name="capacidad" type="number" min={0.01} max={80} step="0.01"
          placeholder="32" value={f.capacidad} onChange={set("capacidad")} error={error?.campo("capacidad_toneladas")} />
        <InputField label="Color" requerido name="color" placeholder="Ej. Azul corporativo" value={f.color} onChange={set("color")}
          error={error?.campo("color")} />
        <InputField label="Odómetro Inicial (Km)" requerido={nuevo} name="odometro" type="number" min={0} max={5000000} step={1}
          value={f.odometro} onChange={set("odometro")} disabled={!nuevo}
          error={error?.campo("odometro_actual")} />
        <SelectField label="Estado Operativo" requerido name="estado" value={f.estado} onChange={set("estado")}
          disabled={!!estadoAutomatico} error={!nuevo && error?.code?.startsWith("RN-0") && error.code !== "RN-03" ? error.message : undefined}>
          {estadoAutomatico && vehiculo && <option value={vehiculo.estado}>{vehiculo.estado === "EN_VIAJE" ? "En Viaje" : "Mant. pendiente"}</option>}
          {ESTADOS_MANUALES.map((s) => <option key={s.valor} value={s.valor}>{s.texto}</option>)}
        </SelectField>
      </form>

      <div className="rule-box">
        <strong>Regla de negocio</strong>
        Una unidad con estado “En Taller” queda bloqueada para asignaciones y despachos hasta volver a “Disponible”.
      </div>

      {error && !error.errors.length && error.code !== "RN-03" && !(error.code?.startsWith("RN-0")) && (
        <div className="alert alert-error" role="alert">{error.message}</div>
      )}
    </Drawer>
  );
}
