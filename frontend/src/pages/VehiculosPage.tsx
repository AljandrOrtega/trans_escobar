import { useState } from "react";
import { Search, Truck } from "lucide-react";
import type { EstadoVehiculo, Vehiculo } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { Kpi } from "../components/ui/Kpi";
import { EstadoVehiculoPill } from "../components/ui/Pills";
import { useDebounce } from "../hooks/useDebounce";
import { useResumenFlota, useVehiculos } from "../hooks/useFlota";
import { etiqueta, formatKm, formatNum, hoyISO } from "../utils/format";
import { VehiculoDrawer } from "./vehiculos/VehiculoDrawer";

const ESTADOS: { valor: EstadoVehiculo | ""; texto: string }[] = [
  { valor: "", texto: "Todos" },
  { valor: "DISPONIBLE", texto: "Disponible" },
  { valor: "EN_VIAJE", texto: "En Viaje" },
  { valor: "EN_TALLER", texto: "En Taller" },
  { valor: "MANTENIMIENTO_PENDIENTE", texto: "Mant. pendiente" },
  { valor: "FUERA_DE_SERVICIO", texto: "Fuera de servicio" },
];

/** UC-03 Gestionar catálogo de flota. */
export function VehiculosPage() {
  const { puede } = useAuth();
  const [q, setQ] = useState("");
  const [estado, setEstado] = useState<EstadoVehiculo | "">("");
  const [page, setPage] = useState(1);
  const busqueda = useDebounce(q);
  const { data, isLoading, error } = useVehiculos({ q: busqueda || undefined, estado: estado || undefined, page, page_size: 25 });
  const resumen = useResumenFlota().data;
  const [editando, setEditando] = useState<Vehiculo | null | undefined>(undefined);
  const editable = puede(P.FLOTA);

  return (
    <>
      <PageHeader
        ruta="Administración / Catálogo de flota"
        titulo="Gestión de Catálogo de Flota"
        descripcion="Registro, actualización de ficha técnica y estado operativo de tractocamiones y semirremolques"
      />
      <div className="page-body">
        <div className="kpi-grid">
          <Kpi tile icono={<Truck />} label="Total unidades en flota" valor={resumen?.total} sub="Catálogo vehicular registrado" />
          <Kpi color="var(--green)" tint="#f0fdf4" label="Disponibles para despacho" valor={resumen?.disponibles} sub="Listas para asignación" />
          <Kpi color="var(--primary)" tint="#eff6ff" label="En viaje / ruta" valor={resumen?.en_viaje} sub="Con operación en curso" />
          <Kpi color="var(--amber)" tint="#fff7ed" label="En taller / mantenimiento" valor={resumen?.en_taller} sub="Bloqueados para despacho" />
        </div>

        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><Truck /></div>
              <div>
                <h2 className="card-title">Tractocamiones y Semirremolques</h2>
                <p className="card-sub">Ficha técnica y disponibilidad operativa</p>
              </div>
            </div>
            <div className="card-tools">
              <div className="search-wrap">
                <Search />
                <input className="input search" placeholder="Buscar por placa o modelo..." value={q}
                  onChange={(e) => { setQ(e.target.value); setPage(1); }} />
              </div>
              <label className="tool-label" htmlFor="filtro-estado">Estado</label>
              <select id="filtro-estado" className="select" value={estado}
                onChange={(e) => { setEstado(e.target.value as EstadoVehiculo | ""); setPage(1); }}>
                {ESTADOS.map((s) => <option key={s.valor} value={s.valor}>{s.texto}</option>)}
              </select>
              {editable && <button className="btn btn-primary" onClick={() => setEditando(null)}>+ Registrar Vehículo</button>}
            </div>
          </div>

          <div className="table-wrap">
            <table className="table table-tall">
              <thead>
                <tr>
                  <th>Nro. de placa</th>
                  <th>Tipo de unidad</th>
                  <th>Marca y modelo</th>
                  <th>Color</th>
                  <th>Capacidad de carga</th>
                  <th>Odómetro acumulado</th>
                  <th>Estado operativo</th>
                </tr>
              </thead>
              <tbody>
                {data?.items.map((v) => (
                  <tr key={v.id} className={editable ? "clickable" : ""} onClick={() => editable && setEditando(v)}
                    title={editable ? "Editar ficha técnica" : undefined}>
                    <td><span className="chip-placa">{v.placa}</span></td>
                    <td className="medium">{etiqueta(v.tipo)}</td>
                    <td>
                      <div className="cell-stack">
                        <span className="strong">{[v.marca, v.modelo].filter(Boolean).join(" ") || "—"}</span>
                        <FichaTecnica v={v} />
                      </div>
                    </td>
                    <td>{v.color ?? "—"}</td>
                    <td className="strong">{v.capacidad_toneladas != null ? `${formatNum(v.capacidad_toneladas)} Tn` : "—"}</td>
                    <td className="strong mono-num">{formatKm(v.odometro_actual)}</td>
                    <td><EstadoVehiculoPill estado={v.estado} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando flota…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
            {data && data.items.length === 0 && <div className="table-empty">No hay unidades que coincidan con el filtro.</div>}
          </div>

          <div className="card-footer">
            <span>
              Mostrando {data?.items.length ?? 0} de {data?.total ?? 0} unidades
              {data && data.total > data.page_size && (
                <>
                  {" · "}
                  <button className="btn btn-soft" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>{" "}
                  <button className="btn btn-soft" disabled={page * data.page_size >= data.total} onClick={() => setPage(page + 1)}>Siguiente</button>
                </>
              )}
            </span>
            <span>Las unidades en taller quedan bloqueadas para despacho</span>
          </div>
        </section>
      </div>

      {editable && <VehiculoDrawer vehiculo={editando} onCerrar={() => setEditando(undefined)} />}
    </>
  );
}

/** "Ficha técnica vigente" salvo que el SOAT o la inspección técnica estén vencidos. */
function FichaTecnica({ v }: { v: Vehiculo }) {
  const hoy = hoyISO();
  const vencidos = [
    v.soat_vencimiento && v.soat_vencimiento < hoy ? "SOAT" : null,
    v.inspeccion_tecnica_vencimiento && v.inspeccion_tecnica_vencimiento < hoy ? "inspección técnica" : null,
  ].filter(Boolean);
  if (vencidos.length === 0) return <span className="cell-sub">Ficha técnica vigente</span>;
  return <span className="cell-sub" style={{ color: "var(--red-text)" }}>Vencido: {vencidos.join(" y ")}</span>;
}
