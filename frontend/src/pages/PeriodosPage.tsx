import { useMemo, useState } from "react";
import { CalendarCheck } from "lucide-react";
import { useAuth } from "../auth/AuthContext";
import { P } from "../auth/permisos";
import { PageHeader } from "../components/PageHeader";
import { ConfirmModal } from "../components/ui/ConfirmModal";
import { useToast } from "../components/ui/Toast";
import { useCerrarPeriodo, usePeriodos, useReabrirPeriodo } from "../hooks/useReportes";
import { formatFechaHora, nombreMes } from "../utils/format";

type Mes = { anio: number; mes: number };

/** Últimos 12 meses, del más reciente al más antiguo (incluye el mes en curso, que aún no se puede cerrar). */
function ultimosMeses(): Mes[] {
  const d = new Date();
  return Array.from({ length: 12 }, (_, i) => {
    const x = new Date(d.getFullYear(), d.getMonth() - i, 1);
    return { anio: x.getFullYear(), mes: x.getMonth() + 1 };
  });
}

/**
 * RN-05 Cierre contable mensual: un mes cerrado no admite registros ni modificaciones (boletas, gastos, liquidaciones,
 * facturas, planillas). El Contador cierra los meses concluidos; solo Gerencia puede reabrirlos, con motivo.
 */
export function PeriodosPage() {
  const { puede } = useAuth();
  const toast = useToast();
  const meses = useMemo(ultimosMeses, []);
  const { data, isLoading, error } = usePeriodos();
  const cerrar = useCerrarPeriodo();
  const reabrir = useReabrirPeriodo();
  const [aCerrar, setACerrar] = useState<Mes | null>(null);
  const [aReabrir, setAReabrir] = useState<Mes | null>(null);
  const hoy = new Date();
  const enCurso = (m: Mes) => m.anio === hoy.getFullYear() && m.mes === hoy.getMonth() + 1;
  const registro = (m: Mes) => data?.find((p) => p.anio === m.anio && p.mes === m.mes);

  return (
    <>
      <PageHeader ruta="Contabilidad / Cierre contable" titulo="Cierre de Periodos Contables" salir="corto"
        descripcion="Los meses cerrados quedan inalterables: no admiten boletas, gastos, liquidaciones, facturas ni cambios en planillas" />
      <div className="page-body">
        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><CalendarCheck /></div>
              <div>
                <h2 className="card-title">Periodos de los últimos 12 meses</h2>
                <p className="card-sub">Cierre el mes cuando todas sus boletas, gastos y liquidaciones estén registrados</p>
              </div>
            </div>
          </div>
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Periodo</th><th>Estado</th><th>Cerrado el</th><th>Acciones</th></tr></thead>
              <tbody>
                {meses.map((m) => {
                  const p = registro(m);
                  const cerrado = p?.estado === "CERRADO";
                  return (
                    <tr key={`${m.anio}-${m.mes}`}>
                      <td className="strong">{nombreMes(m.mes, m.anio)}</td>
                      <td>
                        <span className={`pill pill-dot ${cerrado ? "pill-slate" : "pill-green"}`}>{cerrado ? "Cerrado" : enCurso(m) ? "En curso" : "Abierto"}</span>
                      </td>
                      <td className="small-text">{cerrado && p?.cerrado_en ? formatFechaHora(p.cerrado_en) : "—"}</td>
                      <td>
                        {!cerrado && !enCurso(m) && puede(P.PERIODOS_CERRAR) && (
                          <button className="btn btn-soft" onClick={() => setACerrar(m)}>Cerrar mes</button>
                        )}
                        {cerrado && puede(P.PERIODOS_REABRIR) && (
                          <button className="btn btn-soft" onClick={() => setAReabrir(m)}>Reabrir</button>
                        )}
                        {enCurso(m) && <span className="cell-sub">Se cierra al concluir el mes</span>}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando periodos…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
          </div>
          <div className="card-footer">
            <span>El cierre y la reapertura quedan registrados en la bitácora de auditoría</span>
            <span>Solo Gerencia puede reabrir un mes cerrado</span>
          </div>
        </section>
      </div>

      <ConfirmModal abierto={!!aCerrar} onCerrar={() => setACerrar(null)} titulo="Cerrar mes contable" textoConfirmar="Cerrar mes"
        onConfirmar={async () => { await cerrar.mutateAsync(aCerrar!); toast(`${nombreMes(aCerrar!.mes, aCerrar!.anio)} cerrado`); }}>
        <strong>{aCerrar && nombreMes(aCerrar.mes, aCerrar.anio)}</strong> quedará inalterable: no se podrán registrar ni modificar boletas,
        gastos, liquidaciones, facturas ni planillas de ese mes. Solo Gerencia podrá reabrirlo.
      </ConfirmModal>
      <ConfirmModal abierto={!!aReabrir} onCerrar={() => setAReabrir(null)} titulo="Reabrir mes contable" eyebrow="Gerencia"
        textoConfirmar="Reabrir mes" pedirMotivo="Motivo de la reapertura" peligro
        onConfirmar={async (motivo) => { await reabrir.mutateAsync({ ...aReabrir!, motivo }); toast(`${nombreMes(aReabrir!.mes, aReabrir!.anio)} reabierto`); }}>
        <strong>{aReabrir && nombreMes(aReabrir.mes, aReabrir.anio)}</strong> volverá a admitir registros y cambios. Use esta opción solo
        para corregir errores autorizados.
      </ConfirmModal>
    </>
  );
}
