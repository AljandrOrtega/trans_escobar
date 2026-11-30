import { useState } from "react";
import { Wrench } from "lucide-react";
import type { OrdenTrabajo } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { TipoMantPill } from "../components/ui/Pills";
import { useOrdenesTrabajo } from "../hooks/useFlota";
import { formatDec, formatFechaCorta } from "../utils/format";
import { IntervencionModal } from "./mantenimiento/IntervencionModal";

/** UC-20 Órdenes de trabajo y mantenimiento (historial de taller). */
export function OrdenesTallerPage() {
  const { puede } = useAuth();
  const [page, setPage] = useState(1);
  const { data, isLoading, error } = useOrdenesTrabajo({ page, page_size: 25 });
  const [nueva, setNueva] = useState(false);
  return (
    <>
      <PageHeader ruta="Administración / Órdenes de taller" titulo="Órdenes de Trabajo y Mantenimiento"
        descripcion="Registro de intervenciones mecánicas, costos y liberación de unidades" accionesAlFinal
        acciones={puede(P.MANT) && <button className="btn btn-primary" onClick={() => setNueva(true)}>+ Nueva Intervención</button>} />
      <div className="page-body">
        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><Wrench /></div>
              <div>
                <h2 className="card-title">Historial de Taller</h2>
                <p className="card-sub">Intervenciones concluidas y unidades liberadas</p>
              </div>
            </div>
            <span className="badge-count">{data?.total ?? 0} órdenes registradas</span>
          </div>
          <OrdenesTabla items={data?.items} />
          {isLoading && <div className="table-empty">Cargando órdenes…</div>}
          {error && <div className="table-empty" role="alert">{error.message}</div>}
          {data && data.items.length === 0 && <div className="table-empty">Aún no hay intervenciones registradas.</div>}
          <div className="card-footer">
            <span>
              Mostrando {data?.items.length ?? 0} intervenciones de mantenimiento
              {data && data.total > data.page_size && (
                <>
                  {" · "}
                  <button className="btn btn-soft" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>{" "}
                  <button className="btn btn-soft" disabled={page * data.page_size >= data.total} onClick={() => setPage(page + 1)}>Siguiente</button>
                </>
              )}
            </span>
            <span>Toda unidad liberada vuelve a estar disponible para despacho</span>
          </div>
        </section>
      </div>
      <IntervencionModal abierto={nueva} onCerrar={() => setNueva(false)} />
    </>
  );
}


export function OrdenesTabla({ items, detalle }: { items?: OrdenTrabajo[]; detalle?: boolean }) {
  return (
    <div className="table-wrap">
      <table className="table table-lg">
        <thead>
          <tr>
            <th>{detalle ? "Fecha de ingreso" : "Fecha"}</th>
            {!detalle && <th>Placa del tractocamión</th>}
            <th>Tipo de mantenimiento</th><th>Taller / proveedor{detalle ? "" : " externo"}</th>
            {detalle && <th>Detalle del servicio</th>}
            <th>Costo repuestos{detalle ? "" : " (Bs.)"}</th><th>Costo mano de obra{detalle ? "" : " (Bs.)"}</th><th>Costo total</th>
          </tr>
        </thead>
        <tbody>
          {items?.map((o) => (
            <tr key={o.id}>
              <td className="small-text strong">{formatFechaCorta(o.fecha_salida ?? o.fecha_ingreso)}</td>
              {!detalle && <td><span className="chip-placa">{o.vehiculo_placa}</span></td>}
              <td><TipoMantPill tipo={o.tipo} /></td>
              <td>
                <div className="cell-stack">
                  <span className="strong small-strong">{o.taller_proveedor}</span>
                  <span className="cell-sub">{detalle ? "Proveedor registrado en la orden" : "Proveedor externo registrado"}</span>
                </div>
              </td>
              {detalle && <td className="small-text desc-cell">{o.descripcion}</td>}
              <td className="medium">{formatDec(o.costo_repuestos)}{detalle ? " Bs." : ""}</td>
              <td className="medium">{formatDec(o.costo_mano_obra)}{detalle ? " Bs." : ""}</td>
              <td className="strong">{formatDec(o.costo_total)} Bs.</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
