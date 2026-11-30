from functools import lru_cache
from zoneinfo import ZoneInfo

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración leída desde variables de entorno / archivo .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Sistema de Control de Fletes"
    APP_ENV: str = "development"

    DATABASE_URL: str
    DB_POOL_SIZE: int = 10  # conexiones que se mantienen abiertas (abrir una nueva a Supabase cuesta ~1,5 s)
    DB_MAX_OVERFLOW: int = 5
    DB_ECHO: bool = False

    SECRET_KEY: str = "dev-inseguro-cambiar"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 600  # una jornada laboral

    CORS_ORIGINS: str = "http://localhost:5173"
    APP_TIMEZONE: str = "America/La_Paz"

    ADMIN_USERNAME: str = "gerente"
    ADMIN_PASSWORD: str = "Cambiar123!"
    ADMIN_NOMBRE: str = "Gerente General"

    @field_validator("DATABASE_URL")
    @classmethod
    def _usar_driver_psycopg(cls, v: str) -> str:
        # Supabase entrega "postgresql://..." ; SQLAlchemy necesita el driver explícito.
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://"):]
        if v.startswith("postgresql://"):
            v = "postgresql+psycopg://" + v[len("postgresql://"):]
        return v

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.APP_TIMEZONE)

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
