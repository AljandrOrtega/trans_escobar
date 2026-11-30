import type { ViajeDetalle } from "../../api/types";

/** Recuadro "Estado actual" del encabezado del portal del chofer. */
export function EstadoChofer({ viaje }: { viaje?: ViajeDetalle | null }) {
  const [texto, clase] = !viaje ? ["Sin viaje asignado", "st-gray"]
    : viaje.estado === "PROGRAMADO" ? ["Viaje programado", "st-blue"]
    : viaje.estado === "CARGA_ENTREGADA" ? ["En destino", "st-green"] : ["En ruta", "st-green"];
  return (
    <div className={`estado-chofer ${clase}`}>
      <i />
      <div><small>Estado actual</small><strong>{texto}</strong></div>
    </div>
  );
}
