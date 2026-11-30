import { formatNum } from "../../utils/format";

export interface Barra {
  etiqueta: string;
  valor: number;
}

/** Barras verticales (UC-22 "Ganancia neta por tractocamión"). La primera barra va resaltada. */
export function BarChart({ datos, alto = 240, unidad = "Bs" }: { datos: Barra[]; alto?: number; unidad?: string }) {
  const max = Math.max(0, ...datos.map((d) => d.valor));
  const min = Math.min(0, ...datos.map((d) => d.valor));
  const rango = max - min || 1;
  const y = (v: number) => ((max - v) / rango) * alto;
  const lineas = [max, (max + min) / 2, min];
  return (
    <div className="bar-chart">
      <div className="bar-plot" style={{ height: alto }}>
        {lineas.map((v, i) => (
          <div key={i} className="bar-grid" style={{ top: y(v) }}>
            <span>{formatNum(Math.round(v))}</span>
          </div>
        ))}
        <div className="bar-cols">
          {datos.map((d, i) => {
            const top = y(Math.max(d.valor, 0));
            const h = Math.max(Math.abs(y(d.valor) - y(0)), 2);
            return (
              <div key={d.etiqueta} className="bar-col">
                <div
                  className={`bar ${i === 0 ? "bar-strong" : ""} ${d.valor < 0 ? "bar-neg" : ""}`}
                  style={{ top, height: h }}
                  title={`${d.etiqueta}: ${formatNum(d.valor)} ${unidad}`}
                />
              </div>
            );
          })}
        </div>
      </div>
      <div className="bar-labels">
        {datos.map((d) => (
          <div key={d.etiqueta} className="bar-label">
            <strong>{d.etiqueta}</strong>
            <span>{formatNum(d.valor)} {unidad}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
