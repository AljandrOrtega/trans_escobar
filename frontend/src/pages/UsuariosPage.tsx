import { useState } from "react";
import { Search, Users } from "lucide-react";
import type { Rol, Usuario } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { PageHeader } from "../components/PageHeader";
import { ActivoPill, RolPill, iniciales } from "../components/ui/Pills";
import { useUsuarios } from "../hooks/usePersonas";
import { useDebounce } from "../hooks/useDebounce";
import { UsuarioDrawer } from "./usuarios/UsuarioDrawer";

const ROLES: { valor: Rol | ""; texto: string }[] = [
  { valor: "", texto: "Todos" },
  { valor: "GERENTE", texto: "Gerente" },
  { valor: "ADMINISTRADOR", texto: "Administrador" },
  { valor: "CONTADOR", texto: "Contador" },
  { valor: "CHOFER", texto: "Chofer" },
];

/** UC-02 Gestionar usuarios, roles y permisos del sistema. */
export function UsuariosPage() {
  const [q, setQ] = useState("");
  const [rol, setRol] = useState<Rol | "">("");
  const [page, setPage] = useState(1);
  const busqueda = useDebounce(q);
  const { data, isLoading, error } = useUsuarios({ q: busqueda || undefined, rol: rol || undefined, page, page_size: 25 });
  const total = useUsuarios({ page_size: 1 }).data?.total;
  // undefined = cerrado · null = nuevo · Usuario = edición
  const [editando, setEditando] = useState<Usuario | null | undefined>(undefined);
  const { usuario: yo } = useAuth();

  return (
    <>
      <PageHeader
        ruta="Administración / Usuarios y roles"
        titulo="Gestión de Usuarios, Roles y Permisos"
        descripcion="Control de cuentas individuales y asignación de accesos por perfil"
      />
      <div className="page-body">
        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><Users /></div>
              <div>
                <h2 className="card-title">Usuarios registrados</h2>
                <p className="card-sub">{total ?? "…"} cuentas en el sistema</p>
              </div>
            </div>
            <div className="card-tools">
              <div className="search-wrap">
                <Search />
                <input className="input search" placeholder="Buscar por nombre o correo..." value={q}
                  onChange={(e) => { setQ(e.target.value); setPage(1); }} />
              </div>
              <label className="tool-label" htmlFor="filtro-rol">Rol</label>
              <select id="filtro-rol" className="select" value={rol} onChange={(e) => { setRol(e.target.value as Rol | ""); setPage(1); }}>
                {ROLES.map((r) => <option key={r.valor} value={r.valor}>{r.texto}</option>)}
              </select>
              <button className="btn btn-primary" onClick={() => setEditando(null)}>+ Crear Nuevo Usuario</button>
            </div>
          </div>

          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Nombre completo</th>
                  <th>Usuario / Correo electrónico</th>
                  <th>Teléfono/Contacto</th>
                  <th>Rol asignado</th>
                  <th>Permisos habilitados</th>
                  <th>Estado</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {data?.items.map((u) => (
                  <tr key={u.id}>
                    <td>
                      <div className="person">
                        <span className="avatar">{iniciales(u.nombre_completo)}</span>
                        <span className="strong">{u.nombre_completo}</span>
                      </div>
                    </td>
                    <td>{u.email ?? u.username}</td>
                    <td className="mono-num">{u.telefono ?? "—"}</td>
                    <td><RolPill rol={u.rol} /></td>
                    <td><Permisos modulos={u.modulos} /></td>
                    <td><ActivoPill activo={u.activo} /></td>
                    <td>
                      {/* Solo un Gerente puede modificar cuentas de Gerente (la API lo rechaza igual) */}
                      {u.rol === "GERENTE" && yo?.rol !== "GERENTE"
                        ? <span className="muted" title="Solo un Gerente puede modificar esta cuenta">Protegido</span>
                        : <button className="btn btn-soft" onClick={() => setEditando(u)}>Editar</button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando usuarios…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
            {data && data.items.length === 0 && <div className="table-empty">No hay usuarios que coincidan con la búsqueda.</div>}
          </div>

          <div className="card-footer">
            <span>
              Mostrando {data?.items.length ?? 0} de {data?.total ?? 0} usuarios
              {data && data.total > data.page_size && (
                <>
                  {" · "}
                  <button className="btn btn-soft" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>{" "}
                  <button className="btn btn-soft" disabled={page * data.page_size >= data.total} onClick={() => setPage(page + 1)}>Siguiente</button>
                </>
              )}
            </span>
            <span>Los cambios de estado se aplican en tiempo real</span>
          </div>
        </section>
      </div>

      <UsuarioDrawer usuario={editando} onCerrar={() => setEditando(undefined)} />
    </>
  );
}

/** "Usuarios y roles · Control de balanza  +3 módulos adicionales" */
function Permisos({ modulos }: { modulos: string[] }) {
  const visibles = modulos.slice(0, 2);
  const resto = modulos.slice(2);
  return (
    <div className="cell-stack perm">
      <span>{visibles.join(" · ") || "—"}</span>
      {resto.length > 0 && (
        <span className="perm-more" title={resto.join(", ")}>
          +{resto.length} {resto.length === 1 ? "módulo adicional" : "módulos adicionales"}
        </span>
      )}
    </div>
  );
}
