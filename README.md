# Sistema Web de Control de Fletes (INF219)

```
React (frontend/)  ──JSON──▶  FastAPI (backend/)  ──SQL por internet──▶  Supabase PostgreSQL
 Vite + TypeScript              Python + SQLAlchemy                        (RLS activado)
```

- **backend/** — API REST que solo devuelve JSON (y PDF/Excel en las rutas de exportación). Contiene todas las reglas de negocio (RN-01…RN-05) y los 27 casos de uso.
- **frontend/** — React + TypeScript. Capa de datos completa (`src/api`, `src/hooks`), login, rutas protegidas y menú por rol, y las pantallas de los diseños de Figma (UC-02 a UC-07, UC-10/11, UC-13 a UC-23 y el portal del chofer UC-17/18). Liquidación de fletes (UC-26) usa el mismo estilo aunque no tiene diseño; Facturación (UC-27) tampoco tiene diseño y sigue el mismo estilo.

## Requisitos previos

Instale esto antes de seguir los pasos (no viene incluido en el repositorio):

| Herramienta | Versión | Para qué | Cómo comprobarla |
|---|---|---|---|
| [Python](https://www.python.org/downloads/) | 3.11 o superior | Backend (FastAPI) | `python --version` |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | reciente | Instala las dependencias del backend y lo ejecuta | `uv --version` |
| [Node.js](https://nodejs.org/) | 20.19+ o 22.12+ (lo exige Vite 8) | Frontend (React) | `node --version` |
| Base de datos PostgreSQL | 15 o superior | Datos del sistema | — |

**Base de datos propia:** el repositorio no incluye ninguna base ni credenciales. Cree una, por ejemplo un proyecto gratuito en [Supabase](https://supabase.com) (recomendado: región **São Paulo**, la más cercana a Bolivia, para que la app responda más rápido), o use un PostgreSQL local.

**Archivo `backend/.env`:** se crea a partir de `backend/.env.example` (paso 1) y necesita tres datos propios:
- `DATABASE_URL`: cadena de conexión de su base (ver más abajo cuál usar en Supabase).
- `SECRET_KEY`: clave larga y aleatoria para firmar las sesiones. Genérela con
  `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- `ADMIN_PASSWORD`: contraseña del usuario Gerente que se crea al inicializar la base.

> El archivo `.env` nunca se sube a GitHub (está en `.gitignore`): cada persona usa sus propias credenciales.

## Puesta en marcha (Windows, PowerShell)

### 1. Backend
```powershell
cd backend
copy .env.example .env        # complete DATABASE_URL, SECRET_KEY y ADMIN_PASSWORD (ver Requisitos previos)
uv sync                       # instala las dependencias de Python
uv run python -m scripts.init_db          # crea tablas, aplica migraciones, activa RLS y crea el usuario gerente
uv run python -m scripts.datos_demo       # (opcional) carga el escenario de demostración completo — solo en una base vacía
uv run uvicorn app.main:app --reload
```
- `init_db` se puede volver a ejecutar sin perder datos: solo agrega las tablas o columnas nuevas.
- `datos_demo` crea flota, conductores, clientes, viajes en todos los estados, gastos, liquidaciones, facturas, órdenes de taller y la planilla del mes. Tarda unos minutos y muestra el avance de cada paso. Se niega a ejecutarse si la base ya tiene vehículos o viajes.
- Documentación interactiva de todos los endpoints: http://localhost:8000/docs
- Prueba de conexión con Supabase: http://localhost:8000/api/health → `"database": "ok"`

**¿Qué cadena usar de Supabase?** *Project Settings → Database → Connection string → URI*. Si tu red no tiene IPv6, usa la del **Session pooler** (host `aws-0-…pooler.supabase.com`, puerto 5432). Termina en `?sslmode=require`.

**Usuarios de demostración** (los crea `datos_demo`, contraseña `Demo1234!`):

| Usuario | Rol |
|---|---|
| `admin` | Administrador |
| `contador`, `seniorito` | Contador |
| `chofer1`, `rsuarez`, `pedropascal` | Chofer (`mlopez` queda inactivo, para probar el bloqueo de acceso) |
| `gerente` | Gerente — su contraseña es `ADMIN_PASSWORD` del `.env` |

> Alternativa más liviana: `uv run python -m scripts.init_db --demo` carga solo unos pocos datos de ejemplo (usuarios `admin`, `contador` y `chofer1`). No la combine con `datos_demo`.

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev                   # http://localhost:5173  (redirige /api al backend en el puerto 8000)
```
Si cambias un esquema en el backend, regenera los tipos con el backend corriendo: `npm run gen:api`.

### 3. Pruebas del backend
Usan **otra** base PostgreSQL vacía (nunca la de producción; puede ser un segundo proyecto de Supabase o un Postgres local):
```powershell
$env:TEST_DATABASE_URL="postgresql://..."; uv run pytest
```

## Cómo se conecta todo (ejemplo: despachar un viaje)
1. La pantalla llama `useCrearViaje().mutateAsync(datos)` (`frontend/src/hooks/useViajes.ts`).
2. El hook usa `viajesApi.crear` → `POST /api/viajes` con el token JWT (`frontend/src/api`).
3. FastAPI (`backend/app/routers/viajes.py`) verifica el permiso `viajes:programar` y llama a `viaje_service.crear`.
4. El servicio valida RN-01/RN-02/RN-04 con bloqueo de filas, guarda en Supabase, cambia el camión a *En viaje* y escribe la bitácora.
5. Devuelve el viaje como JSON; React Query refresca automáticamente viajes, flota, conductores y tableros.

Si una regla se viola, el backend responde `422 {"detail": "mensaje en español", "code": "RN-01"}` y el frontend lo muestra tal cual (`error.message`, `error.code`, `error.campo("placa")`).


## Pruebas y auditoría

Ver **GUIA_PRUEBAS.md**: carga del escenario de demostración (`uv run python -m scripts.datos_demo`) y verificación paso a paso de roles, reglas de negocio y cálculos.
