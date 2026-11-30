import { useEffect, type ReactNode } from "react";
import { X } from "lucide-react";

interface Props {
  abierto: boolean;
  onCerrar: () => void;
  eyebrow?: string;
  titulo: string;
  subtitulo?: string;
  children: ReactNode;
  pie?: ReactNode;
  ancho?: string; // p. ej. "57.5rem"
}

/** Ventana centrada sobre el fondo difuminado (diseños "Programar viaje", "Nueva intervención", UC-16). */
export function Modal({ abierto, onCerrar, eyebrow, titulo, subtitulo, children, pie, ancho }: Props) {
  useEffect(() => {
    if (!abierto) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onCerrar();
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [abierto, onCerrar]);

  if (!abierto) return null;
  return (
    <div className="modal-layer">
      <div className="drawer-backdrop" onClick={onCerrar} />
      <section className="modal" role="dialog" aria-modal="true" aria-label={titulo} style={ancho ? { width: `min(${ancho}, calc(100vw - 2rem))` } : undefined}>
        <header className="modal-header">
          {eyebrow && <div className="eyebrow">{eyebrow}</div>}
          <h2 className="modal-title">{titulo}</h2>
          {subtitulo && <p className="drawer-sub">{subtitulo}</p>}
          <button type="button" className="btn btn-icon drawer-close" onClick={onCerrar} aria-label="Cerrar">
            <X size={16} />
          </button>
        </header>
        <div className="modal-body">{children}</div>
        {pie && <footer className="modal-footer">{pie}</footer>}
      </section>
    </div>
  );
}
