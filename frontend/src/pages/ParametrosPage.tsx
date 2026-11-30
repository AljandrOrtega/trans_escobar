import { useState } from "react";
import { SlidersHorizontal } from "lucide-react";
import { ApiError } from "../api/client";
import type { Parametro } from "../api/types";
import { PageHeader } from "../components/PageHeader";
import { useToast } from "../components/ui/Toast";
import { useActualizarParametro, useParametros } from "../hooks/useReportes";

/** Nombres legibles de cada clave y la unidad que se muestra junto al valor. */
const ETIQUETAS: Record<string, [string, string]> = {
  NOMBRE_EMPRESA: ["Nombre de la empresa", ""],
  NIT_EMPRESA: ["NIT de la empresa", ""],
  MARGEN_MINIMO_PORCENTAJE: ["Margen mínimo por viaje", "%"],
  DIAS_MAX_ANTIGUEDAD_REGISTRO: ["Antigüedad máxima de documentos", "días"],
  DIAS_ALERTA_LICENCIA: ["Aviso de licencia por vencer", "días"],
  DIAS_ALERTA_DOCUMENTOS_VEHICULO: ["Aviso de SOAT / inspección por vencer", "días"],
  PORCENTAJE_ALERTA_MANTENIMIENTO: ["Aviso de mantenimiento próximo", "% del intervalo"],
  META_FACTURACION_MENSUAL: ["Meta de facturación mensual", "Bs"],
  MAX_KM_POR_LECTURA: ["Máximo de km por lectura de odómetro", "km"],
};
const TEXTO = new Set(["NOMBRE_EMPRESA", "NIT_EMPRESA"]);

/** RU-CON-11 Parámetros configurables sin tocar código (Gerencia). */
export function ParametrosPage() {
  const { data, isLoading, error } = useParametros();
  return (
    <>
      <PageHeader ruta="Gerencia / Configuración" titulo="Parámetros del Sistema" salir="corto"
        descripcion="Valores que usan los cálculos, alertas y documentos; los cambios aplican de inmediato y quedan en la bitácora" />
      <div className="page-body">
        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <div className="icon-tile"><SlidersHorizontal /></div>
              <div><h2 className="card-title">Configuración general</h2><p className="card-sub">Edite el valor y presione Guardar en la fila</p></div>
            </div>
          </div>
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Parámetro</th><th>Descripción</th><th>Valor</th><th></th></tr></thead>
              <tbody>{data?.map((p) => <FilaParametro key={p.clave} p={p} />)}</tbody>
            </table>
            {isLoading && <div className="table-empty">Cargando parámetros…</div>}
            {error && <div className="table-empty" role="alert">{error.message}</div>}
          </div>
        </section>
      </div>
    </>
  );
}

function FilaParametro({ p }: { p: Parametro }) {
  const toast = useToast();
  const actualizar = useActualizarParametro();
  const [valor, setValor] = useState(p.valor);
  const [error, setError] = useState<string | null>(null);
  const [nombre, unidad] = ETIQUETAS[p.clave] ?? [p.clave, ""];
  const cambiado = valor.trim() !== p.valor;

  async function guardar() {
    setError(null);
    try {
      await actualizar.mutateAsync({ clave: p.clave, valor: valor.trim() });
      toast(`${nombre} actualizado`);
    } catch (err) {
      setError((err as ApiError).message);
    }
  }

  return (
    <tr>
      <td className="strong">{nombre}</td>
      <td className="small-text desc-cell">{p.descripcion}</td>
      <td>
        <div className="param-valor">
          <input className="input" aria-label={nombre} value={valor} maxLength={200}
            type={TEXTO.has(p.clave) ? "text" : "number"} min={TEXTO.has(p.clave) ? undefined : 0}
            step={TEXTO.has(p.clave) ? undefined : "any"} onChange={(e) => setValor(e.target.value)} />
          {unidad && <span className="cell-sub">{unidad}</span>}
        </div>
        {error && <span className="field-error" role="alert">{error}</span>}
      </td>
      <td>
        <button className="btn btn-soft" disabled={!cambiado || !valor.trim() || actualizar.isPending} onClick={guardar}>Guardar</button>
      </td>
    </tr>
  );
}
