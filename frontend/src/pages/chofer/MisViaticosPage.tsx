import { useState } from "react";
import { ArrowRight } from "lucide-react";
import type { ConceptoFondo } from "../../api/types";
import { PageHeader } from "../../components/PageHeader";
import { EstadoViajePill, GranoPill } from "../../components/ui/Pills";
import { useMiHistorial, useMiViajeActivo } from "../../hooks/useViajes";
import { formatDec, formatFechaCorta } from "../../utils/format";
import { EstadoChofer } from "./EstadoChofer";

const FONDOS: { concepto: ConceptoFondo; letra: string; titulo: string; sub: string }[] = [
  { concepto: "VIATICOS", letra: "Bs", titulo: "Viáticos Efectivo Bs", sub: "Alimentación y hospedaje" },
  { concepto: "PEAJES", letra: "P", titulo: "Saldo Peajes Bs", sub: "Saldo disponible en ruta" },
  { concepto: "COMBUSTIBLE", letra: "D", titulo: "Vales Diésel", sub: "Vales de combustible autorizados" },
];

/** UC-18 Mis viáticos y rutas (portal del chofer) + alt. A historial de viajes realizados. */
export function MisViaticosPage() {
  const { data: v, isLoading, error } = useMiViajeActivo();
  const [tab, setTab] = useState<"activo" | "historial">("activo");
  const suma = (c: ConceptoFondo) => (v?.fondos ?? []).filter((f) => f.concepto === c).reduce((a, f) => a + f.monto, 0);
  return (
    <>
      <PageHeader ruta="Consulta de asignación y fondos" titulo="Mis Viáticos y Rutas"
        descripcion="Revise su ruta activa y los fondos autorizados para el viaje." salir={false} lateral={<EstadoChofer viaje={v} />} />
      <div className="page-body chofer-body">
        <div className="card tabs tabs-card">
          <button type="button" className={`tab ${tab === "activo" ? "active" : ""}`} onClick={() => setTab("activo")}>Ruta y Viáticos Asignados</button>
          <button type="button" className={`tab ${tab === "historial" ? "active" : ""}`} onClick={() => setTab("historial")}>Historial de Viajes Realizados</button>
        </div>
        {tab === "historial" ? <Historial /> : (<>
        {isLoading && <div className="card table-empty">Cargando su asignación…</div>}
        {error && <div className="card table-empty" role="alert">{error.message}</div>}
        {!isLoading && !error && !v && (
          <div className="card empty-state">
            <strong>No tiene ninguna ruta ni viáticos asignados actualmente</strong>
            Cuando el administrador programe su próxima orden de despacho, verá aquí la ruta y los fondos autorizados.
          </div>
        )}
        {v && (
          <div className="chofer-grid">
            <section className="card chofer-card">
              <div className="chofer-head">
                <div><small className="eyebrow">Orden de despacho · {v.codigo}</small><h2>Ruta Asignada</h2></div>
                <EstadoViajePill estado={v.estado} />
              </div>
              <div className="ruta-box">
                <div><small>Origen</small><strong>{v.origen}</strong><span>Punto de carga</span></div>
                <ArrowRight />
                <div><small>Destino</small><strong>{v.destino}</strong><span>Punto de entrega</span></div>
              </div>
              <div className="info-pair">
                <div className="info-cell"><small>Cliente</small><strong>{v.cliente_razon_social}</strong></div>
                <div className="info-cell"><small>Tipo de grano</small><GranoPill nombre={v.producto_nombre} /></div>
              </div>
              <div className="info-cell"><small>Fechas estimadas</small>
                <strong>Salida: {formatFechaCorta(v.fecha_salida_programada)}{v.fecha_llegada_estimada && ` · Llegada estimada: ${formatFechaCorta(v.fecha_llegada_estimada)}`}</strong>
              </div>
              <div className="info-cell"><small>Unidad asignada</small><strong>{v.tractocamion_placa}{v.semirremolque_placa && ` + ${v.semirremolque_placa}`}</strong></div>
            </section>

            <section className="card chofer-card fondos-card">
              <div className="chofer-head">
                <div><small className="eyebrow">Desglose autorizado</small><h2>Fondos Entregados para Ruta</h2></div>
                <div className="total-asignado"><small>Total asignado</small><strong>{formatDec(v.total_fondos)} Bs.</strong></div>
              </div>
              {FONDOS.map((f) => (
                <div key={f.concepto} className="fondo-item">
                  <span className="fondo-ico">{f.letra}</span>
                  <div><small>{f.titulo}</small><strong>{formatDec(suma(f.concepto))} Bs.</strong><span>{f.sub}</span></div>
                </div>
              ))}
            </section>
          </div>
        )}
        </>)}
      </div>
    </>
  );
}

/** UC-18 alt. A: servicios completados previamente por el conductor. */
function Historial() {
  const [page, setPage] = useState(1);
  const { data, isLoading, error } = useMiHistorial(page);
  return (
    <section className="card">
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr><th>Orden</th><th>Fecha de salida</th><th>Ruta</th><th>Cliente</th><th>Grano</th><th>Unidad</th><th>Toneladas</th><th>Estado</th></tr>
          </thead>
          <tbody>
            {data?.items.map((h) => (
              <tr key={h.id}>
                <td><span className="chip-code">{h.codigo}</span></td>
                <td>{formatFechaCorta(h.fecha_salida_programada)}</td>
                <td>{h.origen} → {h.destino}</td>
                <td>{h.cliente_razon_social}</td>
                <td><GranoPill nombre={h.producto_nombre} /></td>
                <td><span className="chip-placa">{h.tractocamion_placa}</span></td>
                <td className="mono-num">{h.toneladas_netas != null ? formatDec(h.toneladas_netas) : "—"}</td>
                <td><EstadoViajePill estado={h.estado} /></td>
              </tr>
            ))}
          </tbody>
        </table>
        {isLoading && <div className="table-empty">Cargando historial…</div>}
        {error && <div className="table-empty" role="alert">{error.message}</div>}
        {data && data.items.length === 0 && <div className="table-empty">Todavía no tiene viajes completados.</div>}
      </div>
      {data && data.total > data.page_size && (
        <div className="card-footer">
          <span>Mostrando {data.items.length} de {data.total} viajes</span>
          <span>
            <button className="btn btn-soft" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>{" "}
            <button className="btn btn-soft" disabled={page * data.page_size >= data.total} onClick={() => setPage(page + 1)}>Siguiente</button>
          </span>
        </div>
      )}
    </section>
  );
}
