"""Crea las tablas en Supabase y carga los datos iniciales.

Uso (desde la carpeta backend/):
    uv run python -m scripts.init_db            # tablas + datos base + usuario Gerente
    uv run python -m scripts.init_db --demo     # además, datos de ejemplo para probar el frontend
    uv run python -m scripts.init_db --sql      # solo escribe scripts/schema.sql (no toca la BD)
"""
import argparse
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

from app.core.config import settings
from app.core.database import SessionLocal, engine
from app.core.security import hash_password
from app.core.timeutils import hoy
from app.models import (
    Base,
    Cliente,
    ComponenteVehiculo,
    Conductor,
    Parametro,
    Producto,
    Ruta,
    Tarifa,
    TipoCambio,
    Usuario,
    Vehiculo,
)
from app.models.enums import Moneda, Rol, TipoVehiculo
from app.services.flota_service import COMPONENTES_DEFAULT
from app.services.parametro_service import DEFAULTS

PRODUCTOS = ["Soya", "Maíz", "Trigo", "Sorgo", "Girasol", "Arroz", "Chía"]


def generar_sql() -> str:
    d = postgresql.dialect()
    partes = ["-- Esquema generado desde los modelos SQLAlchemy (app/models). No editar a mano.\n"]
    for t in Base.metadata.sorted_tables:
        partes.append(str(CreateTable(t).compile(dialect=d)).strip() + ";\n")
        for ix in t.indexes:
            partes.append(str(CreateIndex(ix).compile(dialect=d)).strip() + ";\n")
    partes.append("\n-- Supabase: bloquea el acceso por la API pública (anon/authenticated).\n"
                  "-- El backend se conecta como 'postgres' (dueño de las tablas), que no está sujeto a RLS.\n")
    for t in Base.metadata.sorted_tables:
        partes.append(f"ALTER TABLE {t.name} ENABLE ROW LEVEL SECURITY;\n")
    return "\n".join(partes)


# Cambios a tablas ya creadas (create_all no agrega columnas nuevas). Deben ser idempotentes.
MIGRACIONES = [
    "ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS telefono VARCHAR(30)",
    # UC-04 (diseño): un solo campo "Nombre completo"; n° de licencia opcional
    "ALTER TABLE conductores ADD COLUMN IF NOT EXISTS nombre_completo VARCHAR(160)",
    """DO $$ BEGIN
         IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='conductores' AND column_name='nombres') THEN
           UPDATE conductores SET nombre_completo = trim(nombres || ' ' || apellidos) WHERE nombre_completo IS NULL;
           ALTER TABLE conductores DROP COLUMN nombres;
           ALTER TABLE conductores DROP COLUMN apellidos;
         END IF;
       END $$""",
    "ALTER TABLE conductores ALTER COLUMN nombre_completo SET NOT NULL",
    "ALTER TABLE conductores ALTER COLUMN licencia_numero DROP NOT NULL",
    "ALTER TABLE gastos ADD COLUMN IF NOT EXISTS moneda VARCHAR(30) NOT NULL DEFAULT 'BOB'",
    "ALTER TABLE gastos ADD COLUMN IF NOT EXISTS monto_original NUMERIC(14, 2)",
    "ALTER TABLE gastos ADD COLUMN IF NOT EXISTS tipo_cambio NUMERIC(12, 4)",
    "ALTER TABLE planilla_detalles ADD COLUMN IF NOT EXISTS aprobado BOOLEAN NOT NULL DEFAULT false",
    "UPDATE parametros SET valor='15' WHERE clave='DIAS_ALERTA_LICENCIA' AND valor='30'",
    # Las descripciones visibles ya no llevan códigos internos (UC-xx, RU-xxx-xx, RN-xx)
    r"""UPDATE parametros SET descripcion = regexp_replace(descripcion, '\s*\((UC|RN|RU)-[^)]*\)', '', 'g')
       WHERE descripcion ~ '\((UC|RN|RU)-'""",
]


def crear_tablas() -> None:
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        for sql in MIGRACIONES:
            conn.execute(text(sql))
        for t in Base.metadata.sorted_tables:
            conn.execute(text(f"ALTER TABLE {t.name} ENABLE ROW LEVEL SECURITY"))
    print(f"✔ {len(Base.metadata.tables)} tablas listas (RLS activado)")


def datos_base(db) -> None:
    for nombre in PRODUCTOS:
        if not db.execute(select(Producto).where(Producto.nombre == nombre)).scalar_one_or_none():
            db.add(Producto(nombre=nombre))
    for clave, (valor, desc) in DEFAULTS.items():
        if db.get(Parametro, clave) is None:
            db.add(Parametro(clave=clave, valor=valor, descripcion=desc))
    if not db.execute(select(Usuario).where(Usuario.rol == Rol.GERENTE)).first():
        db.add(Usuario(nombre_completo=settings.ADMIN_NOMBRE, username=settings.ADMIN_USERNAME.lower(),
                       password_hash=hash_password(settings.ADMIN_PASSWORD), rol=Rol.GERENTE, activo=True))
        print(f"✔ Usuario Gerente creado: {settings.ADMIN_USERNAME} / (ADMIN_PASSWORD del .env) — cámbiela al ingresar")
    db.commit()
    print("✔ Productos y parámetros cargados")


def datos_demo(db) -> None:
    if db.execute(select(Cliente)).first():
        print("• Ya existen datos; se omite la carga demo")
        return
    pwd = hash_password("Demo1234!")
    usuarios = {r: Usuario(nombre_completo=n, username=u, password_hash=pwd, rol=r)
                for r, n, u in [(Rol.ADMINISTRADOR, "Ana Administradora", "admin"),
                                (Rol.CONTADOR, "Carlos Contador", "contador"),
                                (Rol.CHOFER, "Juan Pérez", "chofer1")]}
    db.add_all(usuarios.values())
    db.flush()
    clientes = [Cliente(razon_social="Granos del Oriente S.A.", nit="1020304050", telefono="33445566",
                        contacto_nombre="Lucía Rojas"),
                Cliente(razon_social="Agroindustrial Santa Cruz SRL", nit="2030405060", telefono="33221100")]
    rutas = [Ruta(origen="San Julián", destino="Santa Cruz", distancia_km=150),
             Ruta(origen="Cuatro Cañadas", destino="Puerto Quijarro", distancia_km=620),
             Ruta(origen="Pailón", destino="Arica (Chile)", distancia_km=1250)]
    db.add_all(clientes + rutas)
    db.flush()
    soya = db.execute(select(Producto).where(Producto.nombre == "Soya")).scalar_one()
    maiz = db.execute(select(Producto).where(Producto.nombre == "Maíz")).scalar_one()
    db.add_all([
        Tarifa(cliente_id=clientes[0].id, producto_id=soya.id, ruta_id=None, precio_tonelada=Decimal("85"),
               vigente_desde=hoy() - timedelta(days=90)),
        Tarifa(cliente_id=clientes[0].id, producto_id=soya.id, ruta_id=rutas[1].id, precio_tonelada=Decimal("210"),
               vigente_desde=hoy() - timedelta(days=90)),
        Tarifa(cliente_id=clientes[1].id, producto_id=maiz.id, ruta_id=rutas[2].id, precio_tonelada=Decimal("55"),
               moneda=Moneda.USD, vigente_desde=hoy() - timedelta(days=90)),
        TipoCambio(moneda=Moneda.USD, valor=Decimal("6.96"), fecha_vigencia=hoy() - timedelta(days=90)),
    ])
    for placa, tipo, marca, odo in [("2345-ABC", TipoVehiculo.TRACTOCAMION, "Volvo FH", 182_000),
                                    ("3456-BCD", TipoVehiculo.TRACTOCAMION, "Scania R450", 95_500),
                                    ("4567-CDE", TipoVehiculo.VOLQUETA, "Mercedes Actros", 60_200),
                                    ("SR-1001", TipoVehiculo.SEMIRREMOLQUE, "Randon", 120_000),
                                    ("SR-1002", TipoVehiculo.SEMIRREMOLQUE, "Guerra", 40_000)]:
        v = Vehiculo(placa=placa, tipo=tipo, marca=marca, odometro_actual=odo, capacidad_toneladas=Decimal("30"),
                     soat_vencimiento=hoy() + timedelta(days=120))
        for t, n, km in COMPONENTES_DEFAULT[tipo]:
            # algunos componentes cerca de su ciclo para que se vean alertas
            v.componentes.append(ComponenteVehiculo(tipo=t, nombre=n, intervalo_km=km,
                                                    odometro_ultimo_cambio=max(0, odo - int(km * 0.5)),
                                                    fecha_ultimo_cambio=hoy() - timedelta(days=60)))
        db.add(v)
    db.add_all([
        Conductor(usuario_id=usuarios[Rol.CHOFER].id, nombre_completo="Juan Pérez", ci="5544332 SC",
                  licencia_numero="5544332", licencia_categoria="C", licencia_vencimiento=hoy() + timedelta(days=400),
                  sueldo_base=Decimal("3000"), comision_porcentaje=Decimal("8")),
        Conductor(nombre_completo="Pedro Gutiérrez", ci="6655443 SC", licencia_numero="6655443",
                  licencia_categoria="C", licencia_vencimiento=hoy() + timedelta(days=20),
                  sueldo_base=Decimal("3000"), comision_porcentaje=Decimal("8")),
    ])
    db.commit()
    print("✔ Datos demo cargados. Usuarios: admin / contador / chofer1 — contraseña Demo1234!")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--demo", action="store_true", help="Carga datos de ejemplo")
    p.add_argument("--sql", action="store_true", help="Solo genera scripts/schema.sql")
    args = p.parse_args()
    if args.sql:
        destino = Path(__file__).with_name("schema.sql")
        destino.write_text(generar_sql(), encoding="utf-8")
        print(f"✔ {destino}")
        return
    crear_tablas()
    with SessionLocal() as db:
        datos_base(db)
        if args.demo:
            datos_demo(db)


if __name__ == "__main__":
    main()
