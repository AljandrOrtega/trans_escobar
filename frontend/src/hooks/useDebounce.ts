import { useEffect, useState } from "react";

/** Retrasa un valor (p. ej. el texto de búsqueda) para no consultar la API en cada tecla. */
export function useDebounce<T>(valor: T, ms = 300): T {
  const [v, setV] = useState(valor);
  useEffect(() => {
    const t = setTimeout(() => setV(valor), ms);
    return () => clearTimeout(t);
  }, [valor, ms]);
  return v;
}
