import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import type { Rol, Usuario } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { Drawer } from "../../components/ui/Drawer";
import { InputField, SelectField } from "../../components/ui/Field";
import { useToast } from "../../components/ui/Toast";
import { useActualizarUsuario, useCrearUsuario, useResetPassword, useRoles } from "../../hooks/usePersonas";

interface Props {
  usuario: Usuario | null | undefined; // undefined = cerrado, null = nuevo
  onCerrar: () => void;
}

const VACIO = { nombre_completo: "", username: "", email: "", telefono: "", rol: "ADMINISTRADOR" as Rol, password: "", activo: true };
const NOMBRES_ROL: Record<Rol, string> = { GERENTE: "Gerente", ADMINISTRADOR: "Administrador", CONTADOR: "Contador", CHOFER: "Chofer" };

/**
 * UC-02 flujo principal (crear) y flujo alternativo A (editar rol / estado).
 * Diseño provisional basado en el panel "Registrar nuevo vehículo" hasta recibir el diseño propio.
 */
export function UsuarioDrawer({ usuario, onCerrar }: Props) {
  const nuevo = usuario === null;
  const { usuario: yo } = useAuth();
  const toast = useToast();
  const crear = useCrearUsuario();
  const actualizar = useActualizarUsuario();
  const reset = useResetPassword();
  const roles = useRoles();
  const [f, setF] = useState(VACIO);
  const [nuevaClave, setNuevaClave] = useState("");
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    setError(null);
    setNuevaClave("");
    setF(usuario ? { ...VACIO, ...usuario, email: usuario.email ?? "", telefono: usuario.telefono ?? "", password: "" } : VACIO);
  }, [usuario]);

  // Solo un Gerente puede crear o asignar el rol Gerente
  const rolesPermitidos = (roles.data?.map((r) => r.rol) ?? (Object.keys(NOMBRES_ROL) as Rol[]))
    .filter((r) => r !== "GERENTE" || yo?.rol === "GERENTE");
  const esYoMismo = usuario?.id === yo?.id;

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      if (nuevo) {
        await crear.mutateAsync({ nombre_completo: f.nombre_completo, username: f.username, email: f.email || null,
          telefono: f.telefono || null, rol: f.rol, password: f.password });
        toast("Usuario registrado con éxito");
      } else if (usuario) {
        await actualizar.mutateAsync({ id: usuario.id, data: { nombre_completo: f.nombre_completo, email: f.email || null,
          telefono: f.telefono || null, rol: f.rol, activo: f.activo } });
        toast("Cambios guardados");
      }
      onCerrar();
    } catch (err) {
      setError(err as ApiError);
    }
  }

  async function restablecer() {
    if (!usuario) return;
    setError(null);
    try {
      await reset.mutateAsync({ id: usuario.id, password: nuevaClave });
      setNuevaClave("");
      toast("Contraseña restablecida");
    } catch (err) {
      setError(err as ApiError);
    }
  }

  const pendiente = crear.isPending || actualizar.isPending;
  return (
    <Drawer
      abierto={usuario !== undefined}
      onCerrar={onCerrar}
      eyebrow={nuevo ? "Nuevo registro" : "Edición"}
      titulo={nuevo ? "Crear nuevo usuario" : "Editar usuario"}
      subtitulo={nuevo ? "Ingrese los datos personales, el rol y la clave inicial." : "Modifique el rol o el estado de la cuenta."}
      pie={
        <>
          <button type="button" className="btn btn-outline" onClick={onCerrar}>Cancelar</button>
          <button type="submit" form="form-usuario" className="btn btn-primary" disabled={pendiente}>
            {pendiente ? "Guardando…" : nuevo ? "Crear Usuario" : "Guardar Cambios"}
          </button>
        </>
      }
    >
      <form id="form-usuario" className="form-grid" onSubmit={guardar}>
        <InputField className="span-2" label="Nombre completo" requerido name="nombre_completo" placeholder="Ej. Sandra Vidal"
          value={f.nombre_completo} onChange={(e) => setF({ ...f, nombre_completo: e.target.value })}
          error={error?.campo("nombre_completo")} />
        <InputField label="Nombre de usuario" requerido={nuevo} name="username" placeholder="Ej. svidal" disabled={!nuevo}
          value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })}
          error={error?.campo("username") ?? (error?.code === "USUARIO_DUPLICADO" ? error.message : undefined)} />
        <InputField label="Correo electrónico" name="email" type="email" placeholder="Ej. sandra.vidal@transescobar.com"
          value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} error={error?.campo("email")} />
        <InputField label="Teléfono / Contacto" name="telefono" placeholder="Ej. +591 770 218 44"
          value={f.telefono} onChange={(e) => setF({ ...f, telefono: e.target.value })} error={error?.campo("telefono")} />
        <SelectField label="Rol asignado" requerido name="rol" value={f.rol} disabled={esYoMismo}
          onChange={(e) => setF({ ...f, rol: e.target.value as Rol })}>
          {rolesPermitidos.map((r) => <option key={r} value={r}>{NOMBRES_ROL[r]}</option>)}
        </SelectField>
        {nuevo ? (
          <InputField className="span-2" label="Clave inicial" requerido name="password" type="password" minLength={8}
            placeholder="Mínimo 8 caracteres" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })}
            error={error?.campo("password")} />
        ) : (
          <SelectField label="Estado" requerido name="activo" value={f.activo ? "1" : "0"} disabled={esYoMismo}
            onChange={(e) => setF({ ...f, activo: e.target.value === "1" })}>
            <option value="1">Activo</option>
            <option value="0">Inactivo</option>
          </SelectField>
        )}
      </form>

      <div className="rule-box">
        <strong>Permisos por perfil</strong>
        Los módulos habilitados se asignan automáticamente según el rol. Un usuario "Inactivo" no puede iniciar sesión y el
        intento queda registrado en la auditoría.
      </div>

      {!nuevo && usuario && (
        <div>
          <div className="drawer-section-title">Restablecer contraseña</div>
          <div className="inline-form">
            <input className="input" type="password" placeholder="Nueva contraseña (mín. 8 caracteres)" value={nuevaClave}
              onChange={(e) => setNuevaClave(e.target.value)} />
            <button type="button" className="btn btn-outline" disabled={nuevaClave.length < 8 || reset.isPending} onClick={restablecer}>
              Restablecer
            </button>
          </div>
        </div>
      )}

      {error && !error.errors.length && error.code !== "USUARIO_DUPLICADO" && (
        <div className="alert alert-error" role="alert">{error.message}</div>
      )}
    </Drawer>
  );
}
