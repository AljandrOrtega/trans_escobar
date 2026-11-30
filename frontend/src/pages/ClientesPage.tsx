import { useState } from "react";
import { ArrowRight, Building2, CircleDot, Search } from "lucide-react";
import type { ClienteListado } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { Kpi } from "../components/ui/Kpi";
import { GranoPill, iniciales } from "../components/ui/Pills";
import { useClientes, useProductos, useResumenClientes } from "../hooks/useComercial";
import { useDebounce } from "../hooks/useDebounce";
import { formatDec } from "../utils/format";
import { ClienteDrawer } from "./clientes/ClienteDrawer";

/** UC-05 Gestión comercial de clientes y tarifas por grano (con UC-25). */
export function ClientesPage() {
  const { puede } = useAuth();
  const [q, setQ] = useState("");
  const [producto, setProducto] = useState("");
  const [page, setPage] = useState(1);
  const busqueda = useDebounce(q);
  const { data, isLoading, error } = useClientes({ q: busqueda || undefined, producto_id: producto ? Number(producto) : undefined, page, page_size: 25 });
  const r = useResumenClientes().data;
  const productos = useProductos().data ?? [];
  const [editando, setEditando] = useState<ClienteListado | null | undefined>(undefined);
  const editable = puede(P.CLIENTES);

  return (
    <>
      <PageHeader
        ruta="Comercial / Clientes y tarifas"
        titulo="Gestión Comercial de Clientes y Tarifas por Grano"
        descripcion="Registro de clientes corporativos (NIT/Razón Social) y parametrización de costos por tonelada y tramos de ruta"
      />
      <div className="page-body">
        <div className="kpi-grid">
          <Kpi tile icono={<Building2 />} label="Total clientes corporativos activos" valor={r?.activos} sub="Cuentas comerciales vigentes" />
          <Kpi color="#9333ea" tint="#faf5ff" icono={<CircleDot strokeWidth={2.6} />} label="Clientes más rentables" valor={r?.rentables} sub="Seguimiento por utilidad" />
          <Kpi color="var(--primary)" tint="#eff6ff" label="Tipos de grano parametrizados" valor={r?.granos_con_tarifa} sub="Productos con tarifa definida" />
          <Kpi color="var(--green)" tint="#f0fdf4" label="Tarifas vigentes en el periodo" valor={r?.tarifas_vigentes} sub="Contratos tarifarios activos" />
        </div>

        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><Building2 /></div>
              <div>
                <h2 className="card-title">Clientes y tarifas comerciales</h2>
                <p className="card-sub">Razón Social, NIT y costos por ruta</p>
              </div>
            </div>
            <div className="card-tools">
              <div className="search-wrap">
                <Search />
                <input className="input search" placeholder="Buscar Razón Social o NIT..." value={q}
                  onChange={(e) => { setQ(e.target.value); setPage(1); }} />
              </div>
              <label className="tool-label" htmlFor="filtro-grano">Grano</label>
              <select id="filtro-grano" className="select select-wide" value={producto} onChange={(e) => { setProducto(e.target.value); setPage(1); }}>
                <option value="">Todos los granos</option>
                {productos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
              </select>
              {editable && <button className="btn btn-primary" onClick={() => setEditando(null)}>+ Nuevo Cliente / Tarifa</button>}
            </div>
          </div>

          <div className="table-wrap">
            <table className="table table-xl">
              <thead>
                <tr>
                  <th>Razón social</th>
                  <th>NIT</th>
                  <th>Dirección y contacto</th>
                  <th>Tipo de grano / producto</th>
                  <th>Costo acordado por tonelada</th>
                  <th>Rutas principales</th>
                </tr>
              </thead>
              <tbody>
                {data?.items.map((c) => {
                  const t = c.tarifa_principal;
                  return (
                    <tr key={c.id} className={editable ? "clickable" : ""} onClick={() => editable && setEditando(c)}>
                      <td>
                        <div className="person">
                          <span className="avatar">{iniciales(c.razon_social)}</span>
                          <span className="strong">{c.razon_social}</span>
                        </div>
                      </td>
                      <td><span className="chip-ci">{c.nit}</span></td>
                      <td>
                        <div className="cell-stack">
                          <span className="small-text">{c.direccion ?? "—"}</span>
                          {c.telefono && <span className="link-text">{c.telefono}</span>}
                        </div>
                      </td>
                      <td>{t ? <GranoPill nombre={t.producto_nombre} /> : <span className="cell-sub">Sin tarifa vigente</span>}</td>
                      <td>
                        {t && (
                          <div className="cell-stack">
                            <span className="strong">{formatDec(t.precio_tonelada)} {t.moneda === "USD" ? "USD" : "Bs"}/Tn</span>
                            <span className="cell-sub">{c.tarifas_vigentes > 1 ? `${c.tarifas_vigentes} tarifas vigentes` : "Tarifa base vigente"}</span>
                          </div>
                        )}
                      </td>
                      <td>
                        {t?.ruta_origen ? (
                          <span className="route-inline">{t.ruta_origen}<ArrowRight />{t.ruta_destino}</span>
                        ) : <span className="cell-sub">{t ? "Todas las rutas" : "—"}</span>}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando clientes…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
            {data && data.items.length === 0 && <div className="table-empty">No hay clientes que coincidan con el filtro.</div>}
          </div>

          <div className="card-footer">
            <span>Mostrando {data?.items.length ?? 0} de {data?.total ?? 0} clientes corporativos</span>
            <span>Las nuevas tarifas aplican únicamente a viajes programados desde su vigencia</span>
          </div>
        </section>
      </div>

      {editable && <ClienteDrawer cliente={editando} onCerrar={() => setEditando(undefined)} />}
    </>
  );
}
