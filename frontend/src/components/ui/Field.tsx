import { useId, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes } from "react";

interface Base {
  label: ReactNode;
  requerido?: boolean;
  error?: string;
  extra?: ReactNode; // elemento a la derecha de la etiqueta (p. ej. un enlace)
  className?: string;
}

function Wrap({ label, requerido, error, extra, className, children, htmlFor }: Base & { children: ReactNode; htmlFor?: string }) {
  return (
    <div className={`field ${error ? "has-error" : ""} ${className ?? ""}`}>
      <label className="field-label" htmlFor={htmlFor}>
        <span>
          {label}
          {requerido && <span className="req"> *</span>}
        </span>
        {extra}
      </label>
      {children}
      {error && <span className="field-error">{error}</span>}
    </div>
  );
}

export function InputField({ label, requerido, error, extra, className, id, ...props }: Base & InputHTMLAttributes<HTMLInputElement>) {
  const auto = useId();
  const inputId = id ?? props.name ?? auto; // la etiqueta siempre queda asociada al campo
  return (
    <Wrap label={label} requerido={requerido} error={error} extra={extra} className={className} htmlFor={inputId}>
      <input id={inputId} className="input" required={requerido} aria-invalid={!!error} {...props} />
    </Wrap>
  );
}

export function SelectField({ label, requerido, error, extra, className, id, children, ...props }: Base & SelectHTMLAttributes<HTMLSelectElement>) {
  const auto = useId();
  const selectId = id ?? props.name ?? auto;
  return (
    <Wrap label={label} requerido={requerido} error={error} extra={extra} className={className} htmlFor={selectId}>
      <select id={selectId} className="select" required={requerido} aria-invalid={!!error} {...props}>
        {children}
      </select>
    </Wrap>
  );
}
