import { useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, Eye, EyeOff, Info, Lock, Mail, ReceiptText, Scale, TriangleAlert, Wrench, CircleX } from "lucide-react";
import { ApiError, usuarioRecordado } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { Logo } from "../components/Logo";
import "../styles/login.css";

// Simulador de acceso (solo en desarrollo): rellena las cuentas creadas con `init_db --demo`
const SIMULADOR = [
  { etiqueta: "1. Gerente", usuario: "gerente", password: "" }, // la clave es ADMIN_PASSWORD del .env
  { etiqueta: "2. Administrador", usuario: "admin", password: "Demo1234!" },
  { etiqueta: "3. Contador", usuario: "contador", password: "Demo1234!" },
  { etiqueta: "4. Chofer", usuario: "chofer1", password: "Demo1234!" },
];

const FEATURES = [
  { icono: Scale, titulo: "Control Operativo de Balanza", texto: "Registro preciso de cargas y despachos" },
  { icono: ReceiptText, titulo: "Liquidación Financiera", texto: "Gestión transparente de fletes y pagos" },
  { icono: Wrench, titulo: "Mantenimiento por Kilometraje", texto: "Flota segura y siempre en movimiento" },
];

/** UC-01 Iniciar sesión y control de acceso por rol. */
export function LoginPage() {
  const { login, usuario, aviso } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const recordado = usuarioRecordado.get();
  const [form, setForm] = useState({ usuario: recordado, password: "" });
  const [recordar, setRecordar] = useState(!!recordado);
  const [verClave, setVerClave] = useState(false);
  const [rolSim, setRolSim] = useState<number | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [ayudaClave, setAyudaClave] = useState(false);
  const [enviando, setEnviando] = useState(false);

  if (usuario) return <Navigate to="/" replace />;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (!form.usuario.trim() || !form.password) {
      setError(new ApiError(0, "Ingrese su usuario y contraseña", "VALIDACION"));
      return;
    }
    setEnviando(true);
    try {
      await login(form.usuario.trim(), form.password, recordar);
      usuarioRecordado.set(recordar ? form.usuario.trim() : null);
      const desde = (location.state as { desde?: string } | null)?.desde ?? "/";
      navigate(desde, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError(0, "Error inesperado"));
    } finally {
      setEnviando(false);
    }
  }

  const cuentaInactiva = error?.code === "CUENTA_INACTIVA";

  return (
    <div className="login">
      <section className="login-hero">
        <div className="login-brand">
          <Logo />
          <div>
            <div className="brand-name">TRANS. ESCOBAR</div>
            <div className="brand-tag">TRANSPORTE PESADO</div>
          </div>
        </div>
        <div className="login-hero-body">
          <div className="login-kicker">Plataforma integral de transporte</div>
          <h1 className="login-headline">Sistema de Gestión Operativa, Financiera de Fletes y Mantenimiento Preventivo</h1>
          <p className="login-lead">Una solución diseñada para optimizar cada kilómetro de su operación.</p>
          <div className="login-features">
            {FEATURES.map(({ icono: Icono, titulo, texto }) => (
              <div key={titulo} className="login-feature">
                <div className="login-feature-icon"><Icono size={19} strokeWidth={1.8} /></div>
                <div>
                  <strong>{titulo}</strong>
                  <span>{texto}</span>
                </div>
              </div>
            ))}
          </div>
          <div className="login-hero-footer">
            <span>SANTA CRUZ, BOLIVIA</span>
            <span>OPERACIONES QUE AVANZAN</span>
          </div>
        </div>
      </section>

      <section className="login-panel">
        <form className="login-form" onSubmit={onSubmit} noValidate>
          <div className="eyebrow">Portal de acceso</div>
          <h2 className="login-title">Iniciar Sesión</h2>
          <p className="login-sub">Ingrese sus credenciales personales</p>

          {aviso && !error && (
            <div className="alert alert-info login-help">
              <Info size={18} /> <span>{aviso}</span>
            </div>
          )}

          <div className="field">
            <label className="field-label" htmlFor="usuario">Correo electrónico o Usuario</label>
            <div className="input-wrap">
              <Mail className="input-icon" size={18} />
              <input id="usuario" className="input" placeholder="ejemplo@transescobar.com" autoComplete="username"
                value={form.usuario} onChange={(e) => setForm({ ...form, usuario: e.target.value })} required autoFocus={!recordado} />
            </div>
          </div>

          <div className="field">
            <label className="field-label" htmlFor="password">
              <span>Contraseña</span>
              <a href="#" onClick={(e) => { e.preventDefault(); setAyudaClave((v) => !v); }}>¿Olvidó su contraseña?</a>
            </label>
            <div className="input-wrap">
              <Lock className="input-icon" size={18} />
              <input id="password" className="input" type={verClave ? "text" : "password"} placeholder="Ingrese su contraseña"
                autoComplete="current-password" value={form.password} autoFocus={!!recordado}
                onChange={(e) => setForm({ ...form, password: e.target.value })} required />
              <button type="button" className="input-action" onClick={() => setVerClave((v) => !v)}
                aria-label={verClave ? "Ocultar contraseña" : "Mostrar contraseña"}>
                {verClave ? <EyeOff size={20} /> : <Eye size={20} />}
              </button>
            </div>
          </div>
          {ayudaClave && (
            <div className="alert alert-info login-help">
              <Info size={18} />
              <span>Solicite al Administrador que restablezca su contraseña desde Gestión de Usuarios.</span>
            </div>
          )}

          <label className="checkbox">
            <input type="checkbox" checked={recordar} onChange={(e) => setRecordar(e.target.checked)} />
            Recordar mis datos
          </label>

          <button className="btn btn-primary btn-lg btn-block" disabled={enviando}>
            {enviando ? "Ingresando…" : "Iniciar Sesión"} <ArrowRight size={18} />
          </button>

          {import.meta.env.DEV && (
            <>
              <div className="login-divider">Accesos de prueba por rol (solo en desarrollo)</div>
              <div className="role-sim">
                {SIMULADOR.map((r, i) => (
                  <button key={r.usuario} type="button" className={rolSim === i ? "active" : ""}
                    onClick={() => { setRolSim(i); setError(null); setForm({ usuario: r.usuario, password: r.password }); }}>
                    {r.etiqueta}
                  </button>
                ))}
              </div>
            </>
          )}

          {error && (
            <div className="login-alerts" role="alert">
              {cuentaInactiva ? (
                <div className="alert alert-warning">
                  <TriangleAlert size={20} />
                  <span><strong>Cuenta inactiva:</strong> Comuníquese con el administrador</span>
                </div>
              ) : (
                <div className="alert alert-error">
                  <CircleX size={20} />
                  <span><strong>Error:</strong> {error.message}</span>
                </div>
              )}
            </div>
          )}
        </form>
        <p className="login-copy">© {new Date().getFullYear()} Trans. Escobar · Todos los derechos reservados</p>
      </section>
    </div>
  );
}
