"""Medición liviana de rendimiento por petición.

Cuenta las consultas SQL y las idas y vueltas a la base (commit/rollback) que hace cada petición y las devuelve en
el encabezado estándar `Server-Timing`, visible en las herramientas del navegador (pestaña Red → Tiempos):

    Server-Timing: db;desc="6 consultas";dur=812, app;dur=1043

Con la base en otra región, cada ida y vuelta cuesta cientos de milisegundos: este encabezado muestra qué endpoints
hacen demasiadas.
"""
import time
from contextvars import ContextVar

from sqlalchemy import event
from sqlalchemy.engine import Engine
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import settings

# Un dict mutable por petición: los hilos del threadpool reciben una copia del contexto, pero comparten el mismo dict
_stats: ContextVar[dict | None] = ContextVar("rendimiento_stats", default=None)


def instrumentar(engine: Engine) -> None:
    @event.listens_for(engine, "before_cursor_execute")
    def _inicio(conn, cursor, statement, parameters, context, executemany):  # noqa: ANN001
        conn.info.setdefault("t_consulta", []).append(time.perf_counter())

    @event.listens_for(engine, "after_cursor_execute")
    def _fin(conn, cursor, statement, parameters, context, executemany):  # noqa: ANN001
        inicio = conn.info["t_consulta"].pop()
        s = _stats.get()
        if s is not None:
            s["consultas"] += 1
            s["db_ms"] += (time.perf_counter() - inicio) * 1000
            if s["sql"] is not None:  # solo en desarrollo y si se pidió con X-Debug-SQL
                texto = " ".join(statement.split())
                desde = texto.find(" FROM ")
                s["sql"].append((texto[:6] + " …" + texto[desde:] if desde > 0 else texto)[:80])

    for nombre in ("commit", "rollback"):
        @event.listens_for(engine, nombre)
        def _fin_tx(conn, _nombre=nombre):  # noqa: ANN001
            s = _stats.get()
            if s is not None:
                s["consultas"] += 1  # COMMIT / ROLLBACK también es una ida y vuelta


class ServerTimingMiddleware:
    """Middleware ASGI: agrega Server-Timing a cada respuesta de la API."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        depurar = not settings.is_production and (b"x-debug-sql", b"1") in scope.get("headers", [])
        stats = {"consultas": 0, "db_ms": 0.0, "sql": [] if depurar else None}
        token = _stats.set(stats)
        t0 = time.perf_counter()

        async def enviar(message: Message) -> None:
            if message["type"] == "http.response.start":
                total = (time.perf_counter() - t0) * 1000
                valor = (f'db;desc="{stats["consultas"]} consultas";dur={stats["db_ms"]:.0f}, '
                         f'app;dur={total:.0f}').encode()
                cabeceras = message.setdefault("headers", [])
                cabeceras.append((b"server-timing", valor))
                if stats["sql"]:
                    # Sin espacios al inicio/fin: el servidor HTTP rechaza esas cabeceras y corta la conexión
                    lista = " || ".join(stats["sql"]).encode("ascii", "replace")[:1800].strip()
                    cabeceras.append((b"x-debug-sql", lista))
            await send(message)

        try:
            await self.app(scope, receive, enviar)
        finally:
            _stats.reset(token)
