import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import type { Conductor } from "../../api/types";
import { Drawer } from "../../components/ui/Drawer";
import { InputField, SelectField } from "../../components/ui/Field";
import { useToast } from "../../components/ui/Toast";
import { useActualizarConductor, useCrearConductor, useUsuarios } from "../../hooks/usePersonas";
import { hoyISO } from "../../utils/format";

export const CATEGORIAS: Record<string, string> = {
  C: "Categoría C - Transporte Pesado",
  T: "Categoría T - Maquinaria Pesada",
  B: "Categoría B - Transporte Mediano",
};

interface Props {
  conductor: Conductor | null | undefined; // undefined = cerrado, null = nuevo
  onCerrar: () => void;
}

const VACIO = { nombre_completo: "", ci: "", telefono: "", licencia_categoria: "C", licencia_vencimiento: "", usuario_id: "", sueldo: "", comision: "" };

/** UC-04 "Registrar nuevo conductor" (y edición de la ficha). */
export function ConductorDrawer({ conductor, onCerrar }: Props) {
  const nuevo = conductor === null;
  const toast = useToast();
  const crear = useCrearConductor();
  const actualizar = useActualizarConductor();
  const choferes = useUsuarios({ rol: "CHOFER", activo: true, page_size: 100 }).data?.items ?? [];
  const [f, setF] = useState(VACIO);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    setError(null);
    setF(conductor ? {
      nombre_completo: conductor.nombre_completo, ci: conductor.ci, telefono: conductor.telefono ?? "",
      licencia_categoria: conductor.licencia_categoria, licencia_vencimiento: conductor.licencia_vencimiento,
      usuario_id: conductor.usuario_id ? String(conductor.usuario_id) : "",
      sueldo: String(conductor.sueldo_base), comision: String(conductor.comision_porcentaje),
    } : VACIO);
  }, [conductor]);

  // RN-02 en el cliente: aviso inmediato si la fecha ya pasó (el backend lo vuelve a validar)
  const vencida = !!f.licencia_vencimiento && f.licencia_vencimiento < hoyISO();

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    const datos = {
      nombre_completo: f.nombre_completo, ci: f.ci, telefono: f.telefono || null, licencia_categoria: f.licencia_categoria,
      licencia_vencimiento: f.licencia_vencimiento, usuario_id: f.usuario_id ? Number(f.usuario_id) : null,
      sueldo_base: Number(f.sueldo) || 0, comision_porcentaje: Number(f.comision) || 0,
    };
    try {
      if (nuevo) {
        await crear.mutateAsync(datos);
        toast("Conductor registrado con éxito");
      } else if (conductor) {
        await actualizar.mutateAsync({ id: conductor.id, data: datos });
        toast("Ficha del conductor actualizada");
      }
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const pendiente = crear.isPending || actualizar.isPending;
  return (
    <Drawer
      abierto={conductor !== undefined}
      onCerrar={onCerrar}
      eyebrow={nuevo ? "Nuevo registro" : "Edición"}
      titulo={nuevo ? "Registrar nuevo conductor" : "Editar conductor"}
      subtitulo="Registre los datos personales y vigencia de la licencia."
      pie={
        <>
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-conductor" className="btn btn-primary" disabled={pendiente}>
            {pendiente ? "Guardando…" : nuevo ? "Registrar Conductor" : "Guardar Cambios"}
          </button>
        </>
      }
    >
      <form id="form-conductor" className="form-grid" onSubmit={guardar}>
        <InputField label="Nombre Completo" requerido name="nombre_completo" placeholder="Ej. Evans Carrillo"
          value={f.nombre_completo} onChange={(e) => setF({ ...f, nombre_completo: e.target.value })}
          error={error?.campo("nombre_completo")} />
        <InputField label="Cédula de Identidad (CI)" requerido name="ci" placeholder="Ej. 6348291 SC"
          value={f.ci} onChange={(e) => setF({ ...f, ci: e.target.value })}
          error={error?.campo("ci") ?? (error?.status === 409 ? error.message : undefined)} />
        <InputField label="Teléfono de Contacto" requerido name="telefono" placeholder="+591 700 000 00"
          value={f.telefono} onChange={(e) => setF({ ...f, telefono: e.target.value })} error={error?.campo("telefono")} />
        <SelectField label="Categoría de Licencia Profesional" requerido name="licencia_categoria" value={f.licencia_categoria}
          onChange={(e) => setF({ ...f, licencia_categoria: e.target.value })}>
          {Object.entries(CATEGORIAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </SelectField>
        <InputField className="span-2" label="Fecha de Vencimiento de Licencia" requerido name="licencia_vencimiento" type="date"
          value={f.licencia_vencimiento} onChange={(e) => setF({ ...f, licencia_vencimiento: e.target.value })}
          error={error?.campo("licencia_vencimiento") ?? (vencida ? "La licencia ya está vencida" : undefined)} />
        <InputField label="Sueldo base mensual (Bs)" name="sueldo" type="number" min="0" step="0.01" placeholder="Ej. 3200"
          value={f.sueldo} onChange={(e) => setF({ ...f, sueldo: e.target.value })} error={error?.campo("sueldo_base")} />
        <InputField label="Comisión por flete (%)" name="comision" type="number" min="0" max="100" step="0.01" placeholder="Ej. 7"
          value={f.comision} onChange={(e) => setF({ ...f, comision: e.target.value })} error={error?.campo("comision_porcentaje")} />
        {choferes.length > 0 && (
          <SelectField className="span-2" label="Cuenta del Portal del Chofer" name="usuario_id" value={f.usuario_id}
            onChange={(e) => setF({ ...f, usuario_id: e.target.value })}>
            <option value="">Sin cuenta vinculada</option>
            {choferes.map((u) => <option key={u.id} value={u.id}>{u.nombre_completo} ({u.username})</option>)}
          </SelectField>
        )}
      </form>

      <div className="rule-box rule-red">
        <strong>Regla de negocio</strong>
        El sistema impide asignar viajes a cualquier conductor cuya licencia profesional se encuentre vencida.
      </div>

      {error && !error.errors.length && error.status !== 409 && (
        <div className="alert alert-error" role="alert">{error.message}</div>
      )}
    </Drawer>
  );
}
