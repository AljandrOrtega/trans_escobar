from datetime import date, datetime, timezone

from app.core.config import settings


def ahora() -> datetime:
    """Fecha y hora actual con zona horaria (UTC)."""
    return datetime.now(timezone.utc)


def hoy() -> date:
    """Fecha de hoy en la zona horaria del negocio (Bolivia)."""
    return datetime.now(settings.tz).date()
