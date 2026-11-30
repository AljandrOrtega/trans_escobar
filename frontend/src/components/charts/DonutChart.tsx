import type { ReactNode } from "react";

export interface Segmento {
  etiqueta: string;
  valor: number;
  color: string;
}

/** Anillo de proporciones (UC-21 preventivo vs. correctivo, UC-22 estructura de costos). */
export function DonutChart({ datos, centro, sub, tam = 150, grosor = 22 }: {
  datos: Segmento[]; centro?: ReactNode; sub?: ReactNode; tam?: number; grosor?: number;
}) {
  const total = datos.reduce((a, d) => a + Math.max(d.valor, 0), 0);
  const r = (tam - grosor) / 2;
  const c = 2 * Math.PI * r;
  let acumulado = 0;
  return (
    <div className="donut" style={{ width: tam, height: tam }}>
      <svg viewBox={`0 0 ${tam} ${tam}`} width={tam} height={tam} role="img"
        aria-label={datos.map((d) => `${d.etiqueta} ${total ? Math.round((d.valor / total) * 100) : 0}%`).join(", ")}>
        <circle cx={tam / 2} cy={tam / 2} r={r} fill="none" stroke="#e8edf4" strokeWidth={grosor} />
        {total > 0 && datos.map((d) => {
          const largo = (Math.max(d.valor, 0) / total) * c;
          const seg = (
            <circle key={d.etiqueta} cx={tam / 2} cy={tam / 2} r={r} fill="none" stroke={d.color} strokeWidth={grosor}
              strokeDasharray={`${Math.max(largo - 2, 0)} ${c}`} strokeDashoffset={-acumulado}
              transform={`rotate(-90 ${tam / 2} ${tam / 2})`} />
          );
          acumulado += largo;
          return seg;
        })}
      </svg>
      <div className="donut-center">
        <strong>{centro}</strong>
        {sub && <span>{sub}</span>}
      </div>
    </div>
  );
}

export function Leyenda({ datos, total }: { datos: Segmento[]; total?: number }) {
  const t = total ?? datos.reduce((a, d) => a + d.valor, 0);
  return (
    <div className="legend">
      {datos.map((d) => (
        <div key={d.etiqueta} className="legend-item">
          <i style={{ background: d.color }} />
          <div>
            <strong>{d.etiqueta}</strong>
            <span>{t ? Math.round((d.valor / t) * 100) : 0}%{d.valor !== undefined && ` · ${new Intl.NumberFormat("es-BO", { maximumFractionDigits: 0 }).format(d.valor)} Bs.`}</span>
          </div>
        </div>
      ))}
    </div>
  );
}
