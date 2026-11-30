"""Punto de entrada de la API.  Ejecutar:  uv run uvicorn app.main:app --reload"""
import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.core.exceptions import register_exception_handlers
from app.core.rendimiento import ServerTimingMiddleware, instrumentar
from app.routers import (
    administracion,
    auth,
    catalogos,
    chofer,
    clientes,
    conductores,
    facturas,
    gastos,
    liquidaciones,
    mantenimiento,
    planillas,
    reportes,
    tarifas,
    usuarios,
    vehiculos,
    viajes,
)

log = logging.getLogger("uvicorn.error")


def _precalentar_pool() -> None:
    """Abre en paralelo las conexiones del pool al iniciar: abrir una conexión a Supabase cuesta ~1,5 s y, sin esto,
    lo pagaban los primeros usuarios (una pantalla con 6 consultas simultáneas tardaba más de 5 s)."""
    def abrir(_):
        try:
            return engine.connect()
        except Exception:  # noqa: BLE001 — si la base no responde, el primer uso lo reintentará
            return None

    with ThreadPoolExecutor(max_workers=settings.DB_POOL_SIZE) as ex:
        conexiones = list(ex.map(abrir, range(settings.DB_POOL_SIZE)))
    for c in conexiones:
        if c is not None:
            c.close()  # vuelve al pool, abierta y lista
    log.info("Pool de base de datos precalentado (%s conexiones)", sum(c is not None for c in conexiones))


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.SECRET_KEY.startswith("dev-") or len(settings.SECRET_KEY) < 32:
        log.warning("SECRET_KEY débil o por defecto: configure una clave larga en el archivo .env")
    # En segundo plano: el servidor acepta peticiones mientras se abren las conexiones
    threading.Thread(target=_precalentar_pool, daemon=True).start()
    yield


app = FastAPI(
    lifespan=lifespan,
    title=settings.APP_NAME,
    version="1.0.0",
    description="API JSON del Sistema Web de Control Operativo y Financiero de Fletes. "
                "Todas las rutas (excepto /api/auth/login y /api/health) requieren `Authorization: Bearer <token>`.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition", "Server-Timing"],
)
register_exception_handlers(app)
instrumentar(engine)
app.add_middleware(ServerTimingMiddleware)

for r in (auth, usuarios, vehiculos, conductores, clientes, catalogos, tarifas, viajes, chofer, gastos,
          liquidaciones, facturas, planillas, mantenimiento, reportes, administracion):
    app.include_router(r.router, prefix="/api")


@app.get("/api/health", tags=["Sistema"])
def health():
    """Verifica que la API responde y que la conexión con Supabase funciona."""
    try:
        with engine.connect() as conn:
            conn.execute(text("select 1"))
        db = "ok"
    except Exception as e:  # noqa: BLE001
        db = f"error: {e.__class__.__name__}"
    return {"status": "ok", "database": db, "env": settings.APP_ENV}

