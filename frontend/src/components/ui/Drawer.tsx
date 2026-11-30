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
}

/** Panel lateral derecho con fondo difuminado (diseño "Registrar nuevo vehículo"). */
export function Drawer({ abierto, onCerrar, eyebrow, titulo, subtitulo, children, pie }: Props) {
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
    <>
      <div className="drawer-backdrop" onClick={onCerrar} />
      <aside className="drawer" role="dialog" aria-modal="true" aria-label={titulo}>
        <header className="drawer-header">
          {eyebrow && <div className="eyebrow">{eyebrow}</div>}
          <h2 className="drawer-title">{titulo}</h2>
          {subtitulo && <p className="drawer-sub">{subtitulo}</p>}
          <button type="button" className="btn btn-icon drawer-close" onClick={onCerrar} aria-label="Cerrar">
            <X size={16} />
          </button>
        </header>
        <div className="drawer-body">{children}</div>
        {pie && <footer className="drawer-footer">{pie}</footer>}
      </aside>
    </>
  );
}
