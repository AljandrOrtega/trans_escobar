import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import type { ClienteListado } from "../../api/types";
import { Drawer } from "../../components/ui/Drawer";
import { InputField, SelectField } from "../../components/ui/Field";
import { useToast } from "../../components/ui/Toast";
import { useActualizarCliente, useAltaComercial, useProductos } from "../../hooks/useComercial";
import { hoyISO } from "../../utils/format";
import { TarifasCliente } from "./TarifasCliente";

interface Props {
  cliente: ClienteListado | null | undefined; // undefined = cerrado, null = nuevo
  onCerrar: () => void;
}

const VACIO = { razon_social: "", nit: "", telefono: "", direccion: "", contacto_nombre: "", contacto_email: "", activo: "1",
  producto_id: "", precio: "", origen: "", destino: "", vigente_desde: "" };

/** UC-05 "Nuevo cliente / Tarifa": registra el cliente, su ruta y la tarifa por tonelada en una sola operación. */
export function ClienteDrawer({ cliente, onCerrar }: Props) {
  const nuevo = cliente === null;
  const toast = useToast();
  const alta = useAltaComercial();
  const actualizar = useActualizarCliente();
  const productos = useProductos().data ?? [];
  const [f, setF] = useState(VACIO);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    setError(null);
    setF(cliente ? { ...VACIO, razon_social: cliente.razon_social, nit: cliente.nit, telefono: cliente.telefono ?? "",
      direccion: cliente.direccion ?? "", contacto_nombre: cliente.contacto_nombre ?? "", contacto_email: cliente.contacto_email ?? "",
      activo: cliente.activo ? "1" : "0" }
      : { ...VACIO, vigente_desde: hoyISO() });
  }, [cliente]);
  useEffect(() => {
    if (nuevo && !f.producto_id && productos.length) setF((x) => ({ ...x, producto_id: String(productos[0].id) }));
  }, [nuevo, productos, f.producto_id]);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      if (nuevo) {
        await alta.mutateAsync({ razon_social: f.razon_social, nit: f.nit, telefono: f.telefono, direccion: f.direccion,
          contacto_nombre: f.contacto_nombre.trim() || null, contacto_email: f.contacto_email.trim() || null,
          producto_id: Number(f.producto_id), precio_tonelada: Number(f.precio), moneda: "BOB", origen: f.origen, destino: f.destino,
          vigente_desde: f.vigente_desde });
        toast("Cliente y tarifa registrados");
      } else if (cliente) {
        await actualizar.mutateAsync({ id: cliente.id, data: { razon_social: f.razon_social, nit: f.nit,
          telefono: f.telefono || null, direccion: f.direccion || null,
          contacto_nombre: f.contacto_nombre.trim() || null, contacto_email: f.contacto_email.trim() || null, activo: f.activo === "1" } });
        toast("Datos del cliente actualizados");
      }
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const nitError = error?.campo("nit") ?? (error?.code === "NIT_DUPLICADO" ? error.message : undefined);
  const pendiente = alta.isPending || actualizar.isPending;
  return (
    <Drawer
      abierto={cliente !== undefined}
      onCerrar={onCerrar}
      eyebrow={nuevo ? "Nuevo registro" : "Edición"}
      titulo={nuevo ? "Nuevo cliente / Tarifa" : "Editar cliente y tarifas"}
      subtitulo={nuevo ? "Registre la información tributaria, el contacto y la configuración tarifaria." : "Actualice los datos del cliente y sus tarifas por producto y ruta."}
      pie={
        <>
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-cliente" className="btn btn-primary" disabled={pendiente}>
            {pendiente ? "Guardando…" : nuevo ? "Crear Cliente y Tarifa" : "Guardar Cambios"}
          </button>
        </>
      }
    >
      <form id="form-cliente" className="form-grid" onSubmit={guardar}>
        <InputField className="span-2" label="Razón Social" requerido name="razon_social" placeholder="Ej. Industria Agrícola S.A."
          value={f.razon_social} onChange={(e) => setF({ ...f, razon_social: e.target.value })} error={error?.campo("razon_social")} />
        <InputField label="Número de Identificación Tributaria (NIT)" requerido name="nit" placeholder="Ej. 1028491026"
          inputMode="numeric" value={f.nit} onChange={(e) => setF({ ...f, nit: e.target.value })} error={nitError} />
        <InputField label="Teléfono" requerido={nuevo} name="telefono" placeholder="+591 300 000 00"
          value={f.telefono} onChange={(e) => setF({ ...f, telefono: e.target.value })} error={error?.campo("telefono")} />
        <InputField className="span-2" label="Dirección" requerido={nuevo} name="direccion" placeholder="Dirección comercial completa"
          value={f.direccion} onChange={(e) => setF({ ...f, direccion: e.target.value })} error={error?.campo("direccion")} />
        <InputField label="Persona de contacto" name="contacto_nombre" placeholder="Ej. Lucía Rojas" maxLength={120}
          value={f.contacto_nombre} onChange={(e) => setF({ ...f, contacto_nombre: e.target.value })} error={error?.campo("contacto_nombre")} />
        <InputField label="Correo de contacto" name="contacto_email" type="email" placeholder="contacto@empresa.com" maxLength={150}
          value={f.contacto_email} onChange={(e) => setF({ ...f, contacto_email: e.target.value })} error={error?.campo("contacto_email")} />
        {!nuevo && (
          <SelectField className="span-2" label="Estado del cliente" requerido value={f.activo} onChange={(e) => setF({ ...f, activo: e.target.value })}
            extra={<span className="field-hint muted">Un cliente inactivo no aparece al programar viajes</span>}>
            <option value="1">Activo</option>
            <option value="0">Inactivo</option>
          </SelectField>
        )}
        {nuevo && (
          <>
            <SelectField label="Tipo de Grano" requerido name="producto_id" value={f.producto_id}
              onChange={(e) => setF({ ...f, producto_id: e.target.value })}>
              {productos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
            </SelectField>
            <InputField label="Costo por Tonelada (Bs/Tn)" requerido name="precio" type="number" min="0.01" step="0.01" placeholder="45.00"
              value={f.precio} onChange={(e) => setF({ ...f, precio: e.target.value })} error={error?.campo("precio_tonelada")} />
            <InputField label="Origen de Ruta" requerido name="origen" placeholder="Ej. Cuatro Cañadas"
              value={f.origen} onChange={(e) => setF({ ...f, origen: e.target.value })} error={error?.campo("origen")} />
            <InputField label="Destino de Ruta" requerido name="destino" placeholder="Ej. Puerto Quijarro"
              value={f.destino} onChange={(e) => setF({ ...f, destino: e.target.value })} error={error?.campo("destino")} />
            <InputField className="span-2" label="Vigencia del nuevo tarifario" requerido name="vigente_desde" type="date"
              value={f.vigente_desde} onChange={(e) => setF({ ...f, vigente_desde: e.target.value })} error={error?.campo("vigente_desde")} />
          </>
        )}
      </form>

      {nuevo && (
        <div className="rule-box rule-blue">
          <strong>Aplicación tarifaria</strong>
          La tarifa renegociada aplica exclusivamente a viajes programados desde la fecha de vigencia. No modifica liquidaciones
          históricas.
        </div>
      )}

      {error && !error.errors.length && !nitError && <div className="alert alert-error" role="alert">{error.message}</div>}

      {!nuevo && cliente && <TarifasCliente clienteId={cliente.id} />}
    </Drawer>
  );
}
