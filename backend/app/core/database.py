from collections.abc import Generator

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# Conexión a Supabase PostgreSQL por internet. Cada ida y vuelta a la base cuesta ~250 ms, así que se evitan las
# que no aportan nada:
# - Sin pool_pre_ping (costaba un "SELECT 1" extra en CADA petición). En su lugar las conexiones se renuevan cada
#   3 minutos (pool_recycle), antes de que el pooler de Supabase las cierre por inactividad.
# - prepare_threshold=None: necesario si se usa el "Transaction pooler" (puerto 6543),
#   que no soporta prepared statements. No afecta a conexiones directas.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=False,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_recycle=180,
    echo=settings.DB_ECHO,
    connect_args={"prepare_threshold": None, "connect_timeout": 10},
)
# Para lecturas (GET): sin transacción explícita, así no se envían BEGIN ni COMMIT (dos idas y vueltas menos).
# Comparte el mismo pool; SQLAlchemy restaura el modo normal al devolver la conexión.
engine_lectura = engine.execution_options(isolation_level="AUTOCOMMIT")

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
SessionLectura = sessionmaker(bind=engine_lectura, autoflush=False, expire_on_commit=False)


def get_db(request: Request) -> Generator[Session, None, None]:
    """Una sesión por petición. Hace commit si todo sale bien, rollback si hay error.

    Se usa con Depends(get_db, scope="function"): así el commit ocurre ANTES de enviar la respuesta y, si la base
    rechaza los datos, el usuario recibe el error en vez de un "guardado" que en realidad se perdió.
    Las peticiones GET no modifican datos, por eso usan una sesión sin transacción (más rápida)."""
    db = SessionLectura() if request.method == "GET" else SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
