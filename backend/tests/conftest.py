"""Las pruebas usan una BD PostgreSQL aparte (TEST_DATABASE_URL). ¡Nunca apuntar a la BD de producción!"""
import os

import pytest

TEST_URL = os.environ.get("TEST_DATABASE_URL")
if not TEST_URL:
    pytest.exit("Defina TEST_DATABASE_URL (una base PostgreSQL vacía solo para pruebas)", returncode=1)
os.environ["DATABASE_URL"] = TEST_URL
os.environ.setdefault("SECRET_KEY", "clave-de-pruebas-suficientemente-larga-1234567890")

from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402
from scripts.init_db import datos_base  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        datos_base(db)
    yield
    engine.dispose()


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(app)


def login(client: TestClient, usuario: str, password: str) -> dict:
    r = client.post("/api/auth/login", json={"usuario": usuario, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def gerente(client):
    from app.core.config import settings
    return login(client, settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD)
