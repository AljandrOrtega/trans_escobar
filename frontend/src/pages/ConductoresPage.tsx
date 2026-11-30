import { useState } from "react";
import { Search, UsersRound } from "lucide-react";
import type { Conductor } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { Kpi } from "../components/ui/Kpi";
import { DisponibilidadPill, iniciales } from "../components/ui/Pills";
import { useDebounce } from "../hooks/useDebounce";
import { useConductores, useResumenConductores } from "../hooks/usePersonas";
import { formatFechaLarga } from "../utils/format";
import { CATEGORIAS, ConductorDrawer } from "./conductores/ConductorDrawer";

const ESTADOS = [
  { valor: "", texto: "Todos" },
  { valor: "LIBRE", texto: "Vigente / Disponible" },
  { valor: "ASIGNADO", texto: "En viaje" },
  { valor: "POR_VENCER", texto: "Por vencer" },
  { valor: "LICENCIA_VENCIDA", texto: "Licencia vencida" },
];

/** UC-04 Gestionar conductores y vencimiento de licencias. */
export function ConductoresPage() {
  const { puede } = useAuth();
  const [q, setQ] = useState("");
  const [disp, setDisp] = useState("");
  const [page, setPage] = useState(1);
  const busqueda = useDebounce(q);
  const { data, isLoading, error } = useConductores({ q: busqueda || undefined, disponibilidad: disp || undefined, page, page_size: 25 });
  const r = useResumenConductores().data;
  const [editando, setEditando] = useState<Conductor | null | undefined>(undefined);
  const editable = puede(P.CONDUCTORES);

  return (
    <>
      <PageHeader
        ruta="Administración / Conductores y licencias"
        titulo="Gestión de Conductores y Vencimiento de Licencias"
        descripcion="Administración de choferes y control de vigencia de licencias para asignación de viajes"
      />
      <div className="page-body">
        <div className="kpi-grid">
          <Kpi tile icono={<UsersRound />} label="Total conductores registrados" valor={r?.total} sub="Choferes en el sistema" />
          <Kpi color="var(--green)" tint="#f0fdf4" label="Habilitados para viaje" valor={r?.habilitados} sub="Licencia vigente y disponibles" />
          <Kpi color="var(--orange)" tint="#fff7ed" label="Alertas próximas a vencer" valor={r?.por_vencer} sub="15 días" />
          <Kpi color="var(--red)" tint="#fef2f2" label="Bloqueados por licencia vencida" valor={r?.bloqueados} sub="No autorizados" />
        </div>

        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><UsersRound /></div>
              <div>
                <h2 className="card-title">Choferes y licencias profesionales</h2>
                <p className="card-sub">Vigencia y disponibilidad para asignación</p>
              </div>
            </div>
            <div className="card-tools">
              <div className="search-wrap">
                <Search />
                <input className="input search" placeholder="Buscar por nombre o CI..." value={q}
                  onChange={(e) => { setQ(e.target.value); setPage(1); }} />
              </div>
              <label className="tool-label" htmlFor="filtro-disp">Estado</label>
              <select id="filtro-disp" className="select select-wide" value={disp} onChange={(e) => { setDisp(e.target.value); setPage(1); }}>
                {ESTADOS.map((s) => <option key={s.valor} value={s.valor}>{s.texto}</option>)}
              </select>
              {editable && <button className="btn btn-primary" onClick={() => setEditando(null)}>+ Registrar Conductor</button>}
            </div>
          </div>

          <div className="table-wrap">
            <table className="table table-xl">
              <thead>
                <tr>
                  <th>Nombre completo</th>
                  <th>Cédula de identidad (CI)</th>
                  <th>Teléfono</th>
                  <th>Categoría de licencia profesional</th>
                  <th>Fecha exacta de vencimiento</th>
                  <th>Vigencia y disponibilidad</th>
                </tr>
              </thead>
              <tbody>
                {data?.items.map((c) => (
                  <tr key={c.id} className={editable ? "clickable" : ""} onClick={() => editable && setEditando(c)}
                    title={editable ? "Editar ficha del conductor" : undefined}>
                    <td>
                      <div className="person">
                        <span className="avatar">{iniciales(c.nombre_completo)}</span>
                        <span className="strong">{c.nombre_completo}</span>
                      </div>
                    </td>
                    <td><span className="chip-ci">{c.ci}</span></td>
                    <td>{c.telefono ?? "—"}</td>
                    <td className="medium">{CATEGORIAS[c.licencia_categoria] ?? `Categoría ${c.licencia_categoria}`}</td>
                    <td>
                      <div className="cell-stack">
                        <span className="strong">{formatFechaLarga(c.licencia_vencimiento)}</span>
                        <span className="cell-sub">
                          {c.dias_para_vencer_licencia < 0 ? `Vencida hace ${-c.dias_para_vencer_licencia} días`
                            : c.disponibilidad === "POR_VENCER" ? `Vence en ${c.dias_para_vencer_licencia} días` : "Fecha registrada"}
                        </span>
                      </div>
                    </td>
                    <td><DisponibilidadPill valor={c.disponibilidad} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando conductores…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
            {data && data.items.length === 0 && <div className="table-empty">No hay conductores que coincidan con el filtro.</div>}
          </div>

          <div className="card-footer">
            <span>
              Mostrando {data?.items.length ?? 0} de {data?.total ?? 0} conductores
              {data && data.total > data.page_size && (
                <>
                  {" · "}
                  <button className="btn btn-soft" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>{" "}
                  <button className="btn btn-soft" disabled={page * data.page_size >= data.total} onClick={() => setPage(page + 1)}>Siguiente</button>
                </>
              )}
            </span>
            <span>Una licencia vencida bloquea automáticamente la asignación de viajes</span>
          </div>
        </section>
      </div>

      {editable && <ConductorDrawer conductor={editando} onCerrar={() => setEditando(undefined)} />}
    </>
  );
}
