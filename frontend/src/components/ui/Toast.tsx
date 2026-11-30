import { createContext, useCallback, useContext, useState, type ReactNode } from "react";
import { CircleCheck, CircleX } from "lucide-react";

type Tipo = "success" | "error";
interface Toast { id: number; tipo: Tipo; texto: string }

const ToastCtx = createContext<(texto: string, tipo?: Tipo) => void>(() => {});

/** Mensajes de confirmación ("registro exitoso") que desaparecen solos. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const mostrar = useCallback((texto: string, tipo: Tipo = "success") => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, tipo, texto }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4000);
  }, []);
  return (
    <ToastCtx.Provider value={mostrar}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`alert ${t.tipo === "success" ? "alert-success" : "alert-error"}`}>
            {t.tipo === "success" ? <CircleCheck size={18} /> : <CircleX size={18} />}
            <span>{t.texto}</span>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}

export const useToast = () => useContext(ToastCtx);
