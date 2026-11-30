import type { ReactNode } from "react";
import { CircleDot } from "lucide-react";

interface Props {
  label: string;
  valor?: ReactNode;
  sub?: ReactNode;
  color?: string;   // color del punto / ícono
  tint?: string;    // color del círculo decorativo
  icono?: ReactNode;
  tile?: boolean;   // ícono dentro de un recuadro gris
  sinIcono?: boolean;
  className?: string;
}

/** Tarjeta de indicador con círculo decorativo (todas las pantallas). */
export function Kpi({ label, valor, sub, color, tint, icono, tile, sinIcono, className }: Props) {
  return (
    <div className={`kpi ${className ?? ""}`} style={{ ["--kpi-color" as string]: color, ["--kpi-tint" as string]: tint }}>
      {!sinIcono && <div className={`kpi-icon ${tile ? "tile" : ""}`}>{icono ?? <CircleDot strokeWidth={2.6} />}</div>}
      <div className="kpi-body">
        <div className="kpi-label">{label}</div>
        <div className="kpi-value">{valor ?? "–"}</div>
        {sub && <div className="kpi-sub">{sub}</div>}
      </div>
    </div>
  );
}
