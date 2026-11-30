/**
 * Cliente HTTP único para hablar con FastAPI.
 * - Agrega el token JWT a cada petición.
 * - Convierte los errores del backend ({detail, code, errors}) en ApiError.
 * - Si el token expira (401), avisa a AuthContext con el evento "auth:expired".
 */
const BASE_URL = `${(import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "")}/api`;
const TOKEN_KEY = "fletes.token";

export interface CampoError {
  campo: string;
  mensaje: string;
}

export class ApiError extends Error {
  status: number;
  code: string;
  errors: CampoError[];

  constructor(status: number, detail: string, code = "ERROR", errors: CampoError[] = []) {
    super(detail);
    this.status = status;
    this.code = code;
    this.errors = errors;
  }

  /** Mensaje de error de un campo concreto del formulario (si el backend lo marcó). */
  campo(nombre: string): string | undefined {
    return this.errors.find((e) => e.campo === nombre || e.campo.endsWith(`.${nombre}`))?.mensaje;
  }
}

// ---------- Token ----------
export const tokenStore = {
  get(): string | null {
    try {
      return sessionStorage.getItem(TOKEN_KEY) ?? localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  },
  /** recordar=true guarda la sesión en el equipo; si no, se cierra al cerrar la pestaña. */
  set(token: string, recordar = false) {
    try {
      this.clear();
      (recordar ? localStorage : sessionStorage).setItem(TOKEN_KEY, token);
    } catch {
      /* modo privado: no se puede persistir */
    }
  },
  clear() {
    try {
      localStorage.removeItem(TOKEN_KEY);
      sessionStorage.removeItem(TOKEN_KEY);
    } catch {
      /* ignorar */
    }
  },
};

const USUARIO_KEY = "fletes.usuario-recordado";
/** Nombre de usuario recordado para precargar el login ("Recordar mis datos"). */
export const usuarioRecordado = {
  get(): string {
    try {
      return localStorage.getItem(USUARIO_KEY) ?? "";
    } catch {
      return "";
    }
  },
  set(usuario: string | null) {
    try {
      if (usuario) localStorage.setItem(USUARIO_KEY, usuario);
      else localStorage.removeItem(USUARIO_KEY);
    } catch {
      /* ignorar */
    }
  },
};

// ---------- Utilidades ----------
export type QueryParams = Record<string, string | number | boolean | null | undefined | (string | number)[]>;

function buildUrl(path: string, query?: QueryParams): string {
  const params = new URLSearchParams();
  for (const [k, v] of Object.entries(query ?? {})) {
    if (v === undefined || v === null || v === "") continue;
    if (Array.isArray(v)) v.forEach((item) => params.append(k, String(item)));
    else params.append(k, String(v));
  }
  const qs = params.toString();
  return `${BASE_URL}${path}${qs ? `?${qs}` : ""}`;
}

async function parseError(res: Response): Promise<ApiError> {
  let data: { detail?: unknown; code?: string; errors?: CampoError[] } = {};
  try {
    data = await res.json();
  } catch {
    /* respuesta sin JSON */
  }
  const detail = typeof data.detail === "string" ? data.detail : `Error ${res.status}`;
  if (res.status === 401 && tokenStore.get()) {
    tokenStore.clear();
    window.dispatchEvent(new CustomEvent("auth:expired", { detail }));
  }
  return new ApiError(res.status, detail, data.code, data.errors ?? []);
}

async function send(method: string, path: string, opts: { query?: QueryParams; body?: unknown; signal?: AbortSignal } = {}) {
  const headers: Record<string, string> = { Accept: "application/json" };
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  let res: Response;
  try {
    res = await fetch(buildUrl(path, opts.query), {
      method,
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
      signal: opts.signal,
    });
  } catch (e) {
    if ((e as Error).name === "AbortError") throw e;
    throw new ApiError(0, "No se pudo conectar con el servidor. Verifique su conexión a internet.", "SIN_CONEXION");
  }
  if (!res.ok) throw await parseError(res);
  return res;
}

async function request<T>(method: string, path: string, opts: { query?: QueryParams; body?: unknown; signal?: AbortSignal } = {}): Promise<T> {
  const res = await send(method, path, opts);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

/** Descarga un archivo (PDF/Excel) generado por el backend y lo guarda en el equipo. */
async function download(path: string, query?: QueryParams, nombre?: string): Promise<void> {
  const res = await send("GET", path, { query });
  const blob = await res.blob();
  const disp = res.headers.get("Content-Disposition") ?? "";
  const filename = nombre ?? /filename="?([^"]+)"?/.exec(disp)?.[1] ?? "archivo";
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Abre un PDF del backend en una ventana nueva y lanza la impresión ("Imprimir Directamente"). */
async function imprimir(path: string, query?: QueryParams): Promise<void> {
  const ventana = window.open("", "_blank"); // se abre antes del await para que el navegador no la bloquee
  const res = await send("GET", path, { query });
  const url = URL.createObjectURL(await res.blob());
  if (ventana) {
    ventana.location.href = url;
    ventana.addEventListener("load", () => ventana.print(), { once: true });
  } else {
    window.open(url, "_blank");
  }
}

export const http = {
  get: <T>(path: string, query?: QueryParams, signal?: AbortSignal) => request<T>("GET", path, { query, signal }),
  post: <T>(path: string, body?: unknown, query?: QueryParams) => request<T>("POST", path, { body: body ?? {}, query }),
  put: <T>(path: string, body: unknown) => request<T>("PUT", path, { body }),
  patch: <T>(path: string, body: unknown) => request<T>("PATCH", path, { body }),
  del: <T = void>(path: string) => request<T>("DELETE", path),
  download,
  imprimir,
};
