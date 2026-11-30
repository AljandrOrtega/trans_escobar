# Sistema Web de Control de Fletes (INF219)

```
React (frontend/)  ──JSON──▶  FastAPI (backend/)  ──SQL por internet──▶  Supabase PostgreSQL
 Vite + TypeScript              Python + SQLAlchemy                        (RLS activado)
```

- **backend/** — API REST que solo devuelve JSON (y PDF/Excel en las rutas de exportación). Contiene todas las reglas de negocio (RN-01…RN-05) y los 27 casos de uso.
- **frontend/** — React + TypeScript. Capa de datos completa (`src/api`, `src/hooks`), login, rutas protegidas y menú por rol, y las pantallas de los diseños de Figma (UC-02 a UC-07, UC-10/11, UC-13 a UC-23 y el portal del chofer UC-17/18). Liquidación de fletes (UC-26) usa el mismo estilo aunque no tiene diseño; Facturación (UC-27) tampoco tiene diseño y sigue el mismo estilo.

## Puesta en marcha (Windows, PowerShell)

### 1. Backend
```powershell
cd backend
copy .env.example .env        # y pega tu cadena de Supabase en DATABASE_URL + una SECRET_KEY larga
uv sync
uv run python -m scripts.init_db --demo   # crea tablas, aplica migraciones, activa RLS, usuario gerente y datos de prueba
# Si la base ya existía, ejecute sin --demo: aplica las columnas nuevas sin borrar datos
uv run uvicorn app.main:app --reload
```
- Documentación interactiva de todos los endpoints: http://localhost:8000/docs
- Prueba de conexión con Supabase: http://localhost:8000/api/health → `"database": "ok"`

**¿Qué cadena usar de Supabase?** *Project Settings → Database → Connection string → URI*. Si tu red no tiene IPv6, usa la del **Session pooler** (host `aws-0-…pooler.supabase.com`, puerto 5432). Termina en `?sslmode=require`.

Usuarios que crea `--demo` (contraseña `Demo1234!`): `admin`, `contador`, `chofer1`. El gerente usa `ADMIN_USERNAME`/`ADMIN_PASSWORD` del `.env`.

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
