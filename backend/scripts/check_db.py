"""Diagnostica la conexión a Supabase sin mostrar la contraseña.

Uso (desde backend/):  uv run python -m scripts.check_db
"""
import sys
from urllib.parse import urlsplit

from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

raw = (dotenv_values(".env").get("DATABASE_URL") or "").strip()
if not raw:
    sys.exit("✗ No hay DATABASE_URL en backend/.env")

problemas = []
netloc = urlsplit(raw).netloc
if netloc.count("@") > 1:
    problemas.append("La contraseña contiene '@' sin codificar: cámbiala por %40 (o usa una contraseña sin símbolos).")
if "[" in netloc or "]" in netloc:
    problemas.append("Quedaron los corchetes de [YOUR-PASSWORD]: bórralos, deja solo la contraseña.")
for c in "#/?":
    if c in netloc.split("@")[0]:
        problemas.append(f"La contraseña contiene '{c}' sin codificar (o usa una contraseña solo con letras y números).")

url = make_url(raw.replace("postgresql://", "postgresql+psycopg://", 1))
host = url.host or ""
print(f"usuario : {url.username}")
print(f"host    : {host}:{url.port}")
print(f"base    : {url.database}")
print(f"password: {'(vacía)' if not url.password else f'{len(url.password)} caracteres'}")

if host.startswith("db.") and host.endswith(".supabase.co"):
    problemas.append("Es la 'Direct connection' (solo IPv6). Usa la cadena del 'Session pooler'.")
if "pooler.supabase.com" in host and "." not in (url.username or ""):
    problemas.append("Con el pooler el usuario debe ser 'postgres.<project-ref>', no solo 'postgres'.")
if url.port == 6543:
    problemas.append("Puerto 6543 = Transaction pooler; para este backend usa el Session pooler (5432).")

for p in problemas:
    print("⚠", p)

try:
    with create_engine(url, connect_args={"connect_timeout": 10}).connect() as conn:
        version = conn.execute(text("select version()")).scalar_one()
    print("✔ Conexión OK:", version.split(",")[0])
except Exception as e:  # noqa: BLE001
    msg = str(getattr(e, "orig", e)).splitlines()[0]
    print("✗ Falló la conexión:", msg)
    if "password authentication failed" in msg:
        print("  → La contraseña no coincide. Restablécela en Supabase: Project Settings → Database →"
              " Reset database password, y pégala en .env (no es la contraseña de tu cuenta de Supabase).")
    sys.exit(1)
