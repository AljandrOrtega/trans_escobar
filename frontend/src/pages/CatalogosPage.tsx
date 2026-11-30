import { useState, type FormEvent } from "react";
import { MapPinned, Wheat } from "lucide-react";
import { ApiError } from "../api/client";
import type { Producto, Ruta } from "../api/types";
import { PageHeader } from "../components/PageHeader";
import { useToast } from "../components/ui/Toast";
import { useGuardarProducto, useGuardarRuta, useProductos, useRutas } from "../hooks/useComercial";
import { formatNum } from "../utils/format";

/** Catálogos comerciales: tipos de grano / producto y rutas (origen → destino) que usan tarifas, despachos y reportes. */
export function CatalogosPage() {
  return (
    <>
      <PageHeader ruta="Comercial / Catálogos" titulo="Productos y Rutas" salir="corto"
        descripcion="Tipos de grano y tramos de ruta disponibles para tarifas y órdenes de despacho; desactive en vez de eliminar" />
      <div className="page-body catalogos-grid">
        <Productos />
        <Rutas />
      </div>
    </>
  );
}

function Productos() {
  const toast = useToast();
  const { data, isLoading } = useProductos(null);
  const guardar = useGuardarProducto();
  const [nombre, setNombre] = useState("");
  const [editando, setEditando] = useState<{ id: number; nombre: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function enviar(fn: () => Promise<unknown>, ok: string) {
    setError(null);
    try { await fn(); toast(ok); return true; } catch (err) { setError((err as ApiError).message); return false; }
  }
  async function crear(e: FormEvent) {
    e.preventDefault();
    if (await enviar(() => guardar.mutateAsync({ data: { nombre: nombre.trim(), activo: true } }), "Producto registrado")) setNombre("");
  }
  const cambiar = (p: Producto, cambios: Partial<{ nombre: string; activo: boolean }>) =>
    enviar(() => guardar.mutateAsync({ id: p.id, data: { nombre: p.nombre, activo: p.activo, ...cambios } }), "Producto actualizado");

  return (
    <section className="card">
      <div className="card-header">
        <div className="card-title-group"><div className="icon-tile"><Wheat /></div>
          <div><h2 className="card-title">Tipos de grano / producto</h2><p className="card-sub">{data?.length ?? "…"} registrados</p></div></div>
      </div>
      <form className="filter-row" onSubmit={crear}>
        <div className="field"><label className="field-label" htmlFor="p-nombre">Nuevo producto</label>
          <input id="p-nombre" className="input" required minLength={2} maxLength={60} placeholder="Ej. Trigo duro" value={nombre}
            onChange={(e) => setNombre(e.target.value)} /></div>
        <button className="btn btn-primary" disabled={guardar.isPending}>Agregar</button>
      </form>
      {error && <div className="inline-alert inline-red" role="alert">{error}</div>}
      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>Nombre</th><th>Estado</th><th>Acciones</th></tr></thead>
          <tbody>
            {data?.map((p) => (
              <tr key={p.id}>
                <td>{editando?.id === p.id ? (
                  <input className="input" aria-label="Nombre del producto" minLength={2} maxLength={60} value={editando.nombre}
                    onChange={(e) => setEditando({ ...editando, nombre: e.target.value })} />
                ) : <span className="strong">{p.nombre}</span>}</td>
                <td><span className={`pill pill-dot ${p.activo ? "pill-green" : "pill-slate"}`}>{p.activo ? "Activo" : "Inactivo"}</span></td>
                <td><div className="row-actions">
                  {editando?.id === p.id ? (
                    <>
                      <button className="btn btn-soft" disabled={editando.nombre.trim().length < 2}
                        onClick={async () => { if (await cambiar(p, { nombre: editando.nombre.trim() })) setEditando(null); }}>Guardar</button>
                      <button className="btn btn-soft" onClick={() => setEditando(null)}>Cancelar</button>
                    </>
                  ) : (
                    <>
                      <button className="btn btn-soft" onClick={() => setEditando({ id: p.id, nombre: p.nombre })}>Editar</button>
                      <button className="btn btn-soft" onClick={() => cambiar(p, { activo: !p.activo })}>{p.activo ? "Desactivar" : "Activar"}</button>
                    </>
                  )}
                </div></td>
              </tr>
            ))}
          </tbody>
        </table>
        {isLoading && <div className="table-empty">Cargando productos…</div>}
      </div>
    </section>
  );
}

function Rutas() {
  const toast = useToast();
  const { data, isLoading } = useRutas(null);
  const guardar = useGuardarRuta();
  const VACIA = { origen: "", destino: "", km: "" };
  const [nueva, setNueva] = useState(VACIA);
  const [editando, setEditando] = useState<{ id: number; km: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function enviar(fn: () => Promise<unknown>, ok: string) {
    setError(null);
    try { await fn(); toast(ok); return true; } catch (err) { setError((err as ApiError).message); return false; }
  }
  async function crear(e: FormEvent) {
    e.preventDefault();
    const ok = await enviar(() => guardar.mutateAsync({ data: { origen: nueva.origen.trim(), destino: nueva.destino.trim(),
      distancia_km: nueva.km ? Number(nueva.km) : null, activo: true } }), "Ruta registrada");
    if (ok) setNueva(VACIA);
  }
  const cambiar = (r: Ruta, cambios: Partial<{ distancia_km: number | null; activo: boolean }>) =>
    enviar(() => guardar.mutateAsync({ id: r.id, data: { origen: r.origen, destino: r.destino, distancia_km: r.distancia_km,
      activo: r.activo, ...cambios } }), "Ruta actualizada");

  return (
    <section className="card">
      <div className="card-header">
        <div className="card-title-group"><div className="icon-tile"><MapPinned /></div>
          <div><h2 className="card-title">Rutas</h2><p className="card-sub">La distancia se usa para el kilometraje esperado del viaje</p></div></div>
      </div>
      <form className="filter-row" onSubmit={crear}>
        <div className="field"><label className="field-label" htmlFor="r-o">Origen</label>
          <input id="r-o" className="input" required minLength={2} maxLength={100} value={nueva.origen} onChange={(e) => setNueva({ ...nueva, origen: e.target.value })} /></div>
        <div className="field"><label className="field-label" htmlFor="r-d">Destino</label>
          <input id="r-d" className="input" required minLength={2} maxLength={100} value={nueva.destino} onChange={(e) => setNueva({ ...nueva, destino: e.target.value })} /></div>
        <div className="field field-narrow"><label className="field-label" htmlFor="r-km">Distancia (km)</label>
          <input id="r-km" className="input" type="number" min="1" step="1" value={nueva.km} onChange={(e) => setNueva({ ...nueva, km: e.target.value })} /></div>
        <button className="btn btn-primary" disabled={guardar.isPending}>Agregar</button>
      </form>
      {error && <div className="inline-alert inline-red" role="alert">{error}</div>}
      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>Ruta</th><th>Distancia</th><th>Estado</th><th>Acciones</th></tr></thead>
          <tbody>
            {data?.map((r) => (
              <tr key={r.id}>
                <td className="strong">{r.nombre}</td>
                <td>{editando?.id === r.id ? (
                  <input className="input" type="number" min="1" step="1" aria-label="Distancia en km" value={editando.km}
                    onChange={(e) => setEditando({ ...editando, km: e.target.value })} />
                ) : r.distancia_km ? `${formatNum(r.distancia_km)} km` : "—"}</td>
                <td><span className={`pill pill-dot ${r.activo ? "pill-green" : "pill-slate"}`}>{r.activo ? "Activa" : "Inactiva"}</span></td>
                <td><div className="row-actions">
                  {editando?.id === r.id ? (
                    <>
                      <button className="btn btn-soft"
                        onClick={async () => { if (await cambiar(r, { distancia_km: editando.km ? Number(editando.km) : null })) setEditando(null); }}>Guardar</button>
                      <button className="btn btn-soft" onClick={() => setEditando(null)}>Cancelar</button>
                    </>
                  ) : (
                    <>
                      <button className="btn btn-soft" onClick={() => setEditando({ id: r.id, km: r.distancia_km ? String(r.distancia_km) : "" })}>Editar km</button>
                      <button className="btn btn-soft" onClick={() => cambiar(r, { activo: !r.activo })}>{r.activo ? "Desactivar" : "Activar"}</button>
                    </>
                  )}
                </div></td>
              </tr>
            ))}
          </tbody>
        </table>
        {isLoading && <div className="table-empty">Cargando rutas…</div>}
      </div>
    </section>
  );
}
