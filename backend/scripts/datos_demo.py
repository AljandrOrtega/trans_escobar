"""Escenario de demostración completo para probar y auditar el sistema.

Uso (con la base recién creada por `uv run python -m scripts.init_db`, SIN --demo):
    uv run python -m scripts.datos_demo

Crea flota, conductores, clientes con tarifa, viajes en todos los estados, gastos (Bs y USD),
liquidaciones, órdenes de taller, alertas de mantenimiento y la planilla del mes. Todo se registra
a través de la API, así que pasa por las mismas reglas de negocio (RN-01..RN-05) que la interfaz.
Usuarios: admin / contador / chofer1 / rsuarez / seniorito / pedropascal con clave Demo1234!
(mlopez queda inactivo); gerente con la clave ADMIN_PASSWORD del .env.
"""
import sys
from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.core.timeutils import hoy
from app.main import app
from app.models import ComponenteVehiculo, Producto, Usuario, Vehiculo, Viaje
from app.models.enums import Rol
from scripts.init_db import crear_tablas, datos_base

crear_tablas()
H = hoy()
with SessionLocal() as db:
    if db.execute(select(func.count(Vehiculo.id))).scalar_one() or db.execute(select(func.count(Viaje.id))).scalar_one():
        sys.exit("La base ya tiene vehículos o viajes: el escenario de demostración solo se carga en una base vacía.")
    datos_base(db)
    g = db.query(Usuario).filter_by(username=settings.ADMIN_USERNAME).one()
    g.nombre_completo, g.email, g.telefono = "Cristian Escobar", "cristian.escobar@transescobar.com", "+591 721 445 80"
    pwd = hash_password("Demo1234!")
    for n, u, e, t, r, a in [
        ("Sandra Vidal", "admin", "sandra.vidal@transescobar.com", "+591 770 218 44", Rol.ADMINISTRADOR, True),
        ("Edward Rojas", "contador", "edward.rojas@transescobar.com", "+591 690 314 27", Rol.CONTADOR, True),
        ("Evans Carrillo", "chofer1", "evans.carrillo@transescobar.com", "+591 753 872 11", Rol.CHOFER, True),
        ("Ramiro Suárez", "rsuarez", "ramiro.suarez@transescobar.com", "+591 760 118 02", Rol.CHOFER, True),
        ("María López", "mlopez", "maria.lopez.prueba@transescobar.com", "+591 700 000 01", Rol.CHOFER, False)]:
        if not db.query(Usuario).filter_by(username=u).first():
            db.add(Usuario(nombre_completo=n, username=u, email=e, telefono=t, rol=r, activo=a, password_hash=pwd))
    # Cuentas que se agregaron a mano en la base de prueba (misma clave de demo que las demás)
    for n, u, t, r in [
        ("Josias Chan", "seniorito", "77780901", Rol.CONTADOR),
        ("Pedro Pascal", "pedropascal", "12345678", Rol.CHOFER)]:
        if not db.query(Usuario).filter_by(username=u).first():
            db.add(Usuario(nombre_completo=n, username=u, telefono=t, rol=r, activo=True, password_hash=pwd))
    for nombre in ["Soya Grano", "Maíz Amarillo", "Cereales en general"]:
        if not db.query(Producto).filter_by(nombre=nombre).first():
            db.add(Producto(nombre=nombre))
    db.commit()

c = TestClient(app)


def paso(msg):
    print(f"… {msg}", flush=True)


def login(u, p="Demo1234!"):
    r = c.post("/api/auth/login", json={"usuario": u, "password": p})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def ok(r, st=(200, 201)):
    assert r.status_code in st, f"{r.request.url} {r.status_code}: {r.text}"
    return r.json()


paso("Iniciando sesión (admin, contador, gerente)")
A, C, G = login("admin"), login("contador"), login(settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD)
prod = {p["nombre"]: p["id"] for p in ok(c.get("/api/productos", headers=A))}

# ---------- Flota ----------
paso("Flota")
veh = {}
for placa, tipo, marca, modelo, anio, color, odo in [
        ("4582-TKR", "TRACTOCAMION", "Volvo", "FH16", 2021, "Azul corporativo", 184_000),
        ("3190-FGH", "TRACTOCAMION", "Mercedes-Benz", "Actros 2651", 2020, "Blanco", 203_500),
        ("5012-BOL", "TRACTOCAMION", "Scania", "R450", 2022, "Rojo", 99_100),
        ("3901-KLD", "TRACTOCAMION", "Mercedes-Benz", "Actros 2651", 2019, "Blanco", 203_900),
        ("2764-GSP", "TRACTOCAMION", "Volvo", "FMX 540", 2023, "Gris", 88_900),
        ("7410-ETR", "SEMIRREMOLQUE", "Randon", "Granelero", 2021, "Plata", 120_000),
        ("6724-XPA", "SEMIRREMOLQUE", "Randon", "Carga Seca", 2020, "Plata", 121_890),
        ("8035-RON", "SEMIRREMOLQUE", "Guerra", "Granelero", 2022, "Gris", 80_000),
        ("2841-SCR", "SEMIRREMOLQUE", "Tremac", "Granel 2022", 2022, "Gris aluminio", 176_300)]:
    veh[placa] = ok(c.post("/api/vehiculos", headers=A, json={
        "placa": placa, "tipo": tipo, "marca": marca, "modelo": modelo, "anio": anio, "color": color,
        "capacidad_toneladas": 32, "odometro_actual": odo}))["id"]

# ---------- Conductores ----------
paso("Conductores")
usuarios = {u["username"]: u["id"] for u in ok(c.get("/api/usuarios", headers=A, params={"page_size": 50}))["items"]}
cond = {}
for nombre, ci, cat, dias, sueldo, com, user in [
        ("Evans Carrillo", "6348291 SC", "C", 620, 3200, 7, "chofer1"),
        ("Ramiro Suárez", "5512873 SC", "C", 410, 3200, 7, "rsuarez"),
        ("Carlos Céspedes", "7023418 CB", "C", 9, 3200, 7, None),
        ("Daniela Roca", "8841205 SC", "C", 300, 3200, 7, None),
        ("José Miguel Vargas", "4419087 LP", "T", 200, 3200, 7, None)]:
    cond[nombre] = ok(c.post("/api/conductores", headers=A, json={
        "nombre_completo": nombre, "ci": ci, "telefono": "+591 7" + ci[:7], "licencia_numero": ci.split()[0],
        "licencia_categoria": cat, "licencia_vencimiento": str(H + timedelta(days=dias)), "sueldo_base": sueldo,
        "comision_porcentaje": com, "usuario_id": usuarios.get(user)}))["id"]
# Ficha de Pedro Pascal (vinculada a su cuenta de chofer). Si la fecha original ya pasó, la licencia se extiende 90 días.
venc_pedro = max(date(2027, 2, 1), H + timedelta(days=90))
cond["Pedro Pascal"] = ok(c.post("/api/conductores", headers=A, json={
    "nombre_completo": "Pedro Pascal", "ci": "12345678", "telefono": "12345678", "licencia_categoria": "C",
    "licencia_vencimiento": str(venc_pedro), "sueldo_base": 1200, "comision_porcentaje": 10,
    "usuario_id": usuarios["pedropascal"]}))["id"]

# ---------- Clientes + tarifas (alta comercial) ----------
paso("Clientes, tarifas y rutas")
cli = {}
for rs, nit, dir_, tel, grano, precio, o, d in [
        ("IASA - Industria Agrícola S.A.", "1028491026", "Parque Industrial, Santa Cruz", "+591 336 48210", "Soya Grano", 45, "Cuatro Cañadas", "Puerto Quijarro"),
        ("Agro Silex SRL", "3849201021", "Av. Banzer Km 9, Santa Cruz", "+591 345 10982", "Maíz Amarillo", 42.5, "San Julián", "Santa Cruz"),
        ("Cargill Bolivia", "1020339028", "Carretera al Norte Km 12", "+591 334 40190", "Sorgo", 48, "Pailón", "Puerto Suárez"),
        ("Granos del Oriente S.A.", "1874501024", "Zona Industrial, Montero", "+591 392 24471", "Cereales en general", 40, "Montero", "Santa Cruz"),
        ("Exportadora San Aurelio SRL", "2947101029", "Av. Virgen de Cotoca 4800", "+591 347 78220", "Soya Grano", 46.75, "San Pedro", "Puerto Quijarro")]:
    r = ok(c.post("/api/clientes/alta-comercial", headers=A, json={
        "razon_social": rs, "nit": nit, "direccion": dir_, "telefono": tel, "producto_id": prod[grano],
        "precio_tonelada": precio, "origen": o, "destino": d, "vigente_desde": str(H - timedelta(days=200))}))
    cli[rs] = (r["id"], prod[grano], o, d)
rutas = {(x["origen"], x["destino"]): x["id"] for x in ok(c.get("/api/rutas", headers=A))}
for (o, d), km in {("Cuatro Cañadas", "Puerto Quijarro"): 620, ("San Julián", "Santa Cruz"): 150,
                   ("Pailón", "Puerto Suárez"): 590, ("Montero", "Santa Cruz"): 55,
                   ("San Pedro", "Puerto Quijarro"): 680}.items():
    ok(c.put(f"/api/rutas/{rutas[(o, d)]}", headers=A, json={"origen": o, "destino": d, "distancia_km": km}))

ok(c.post("/api/tipos-cambio", headers=C, json={"moneda": "USD", "valor": 6.96,
                                                 "fecha_vigencia": str(H - timedelta(days=180))}))


def despacho(cliente, unidad, chofer, dias_atras, fondos=(150, 65, 380)):
    """Orden de despacho con una sola unidad (tractocamión o semirremolque)."""
    cid, pid, o, d = cli[cliente]
    # Despachos de más de 25 días: los autoriza Gerencia (la salida no puede ser anterior al plazo de documentos)
    return ok(c.post("/api/viajes", headers=G if dias_atras > 25 else A, json={
        "cliente_id": cid, "producto_id": pid, "origen": o, "destino": d, "tractocamion_id": veh[unidad],
        "conductor_id": cond[chofer],
        "fecha_salida_programada": str(H - timedelta(days=dias_atras)),
        "fondos": [{"concepto": "VIATICOS", "monto": fondos[0]}, {"concepto": "PEAJES", "monto": fondos[1]},
                   {"concepto": "COMBUSTIBLE", "monto": fondos[2], "forma_entrega": "VALE"}]}))


def completar(v, km, neto_tn, dias_atras, merma=0, cerrar=True, gastos=()):
    vid = v["id"]
    det = ok(c.get(f"/api/viajes/{vid}", headers=A))
    ini = det["odometro_actual_tracto"]
    ok(c.post(f"/api/viajes/{vid}/lecturas", headers=A, json={"tipo": "INICIO", "lectura": ini}))
    fecha = str(H - timedelta(days=dias_atras))
    for cat, monto, mon in gastos:
        ok(c.post("/api/gastos", headers=G if dias_atras > 25 else C, json={"viaje_id": vid, "categoria": cat, "monto": monto,
                                                   "moneda": mon, "fecha": fecha}))
    bruto = Decimal(str(neto_tn)) * 1000 + 15000
    W = G if dias_atras > 25 else C  # RN-05: documentos de más de 30 días los autoriza Gerencia
    ok(c.post(f"/api/viajes/{vid}/boleta", headers=W, json={
        "numero_boleta": f"BOL-{98000 + vid}", "fecha_emision": fecha, "peso_bruto_kg": float(bruto),
        "tara_kg": 15000, "odometro_final": ini + km}))
    if cerrar is None:
        return
    liq = ok(c.post("/api/liquidaciones", headers=W, json={"viaje_id": vid, "fecha_liquidacion": fecha,
                                                          "descuento_merma": merma}))
    if cerrar:
        ok(c.post(f"/api/liquidaciones/{liq['id']}/cerrar", headers=W))


# Historial (meses anteriores) → dashboard, planilla y costos
hist = [("IASA - Industria Agrícola S.A.", "4582-TKR", "7410-ETR", "Evans Carrillo", 150, 620, 31.2),
        ("Cargill Bolivia", "3190-FGH", "6724-XPA", "Ramiro Suárez", 120, 590, 29.9),
        ("Agro Silex SRL", "5012-BOL", "8035-RON", "Daniela Roca", 95, 150, 30.4),
        ("Granos del Oriente S.A.", "4582-TKR", "7410-ETR", "Carlos Céspedes", 70, 55, 28.7),
        ("Exportadora San Aurelio SRL", "5012-BOL", "8035-RON", "Evans Carrillo", 50, 680, 32.14),
        ("IASA - Industria Agrícola S.A.", "3190-FGH", "6724-XPA", "Ramiro Suárez", 35, 620, 30.92),
        ("Cargill Bolivia", "4582-TKR", "7410-ETR", "Carlos Céspedes", 25, 590, 31.76),
        ("Granos del Oriente S.A.", "2764-GSP", "8035-RON", "José Miguel Vargas", 22, 55, 29.85),
        ("Exportadora San Aurelio SRL", "4582-TKR", "7410-ETR", "Evans Carrillo", 12, 680, 32.14),
        ("Agro Silex SRL", "5012-BOL", "8035-RON", "Daniela Roca", 8, 150, 31.48),
        ("IASA - Industria Agrícola S.A.", "3190-FGH", "6724-XPA", "Ramiro Suárez", 6, 620, 30.5)]
for i, (cl, t, s, ch, dias, km, tn) in enumerate(hist):
    paso(f"Viaje histórico {i + 1}/{len(hist)}")
    v = despacho(cl, t, ch, dias + 2)
    gastos = [("COMBUSTIBLE", 285 if i % 2 else 38, "BOB" if i % 2 else "USD"), ("PEAJES", 65, "USD" if i % 3 == 0 else "BOB"),
              ("VIATICOS_ADICIONALES", 68, "BOB")]
    if i == 4:
        gastos.append(("EMERGENCIA_RUTA", 95, "BOB"))
    # el último completado queda sin liquidación cerrada (estado "Completado" / gastos "Verificado")
    completar(v, km, tn, dias, merma=120 if i == 3 else 0, cerrar=False if i in (9, 10) else True, gastos=gastos)

# ---------- Órdenes de taller (cerradas) ----------
paso("Órdenes de taller")
for placa, tipo, taller, desc, rep, mo, dias in [
        ("2841-SCR", "CORRECTIVO", "Taller Hidráulico Oriente", "Sustitución de bomba hidráulica y reparación de manguera de alta presión", 3280, 1450, 8),
        ("4582-TKR", "PREVENTIVO", "Volvo Trucks Santa Cruz", "Cambio de aceite, filtro de motor y revisión general de niveles", 1850, 720, 40),
        ("3190-FGH", "PREVENTIVO", "Filtros y Motores SRL", "Cambio de filtros de aire y combustible", 1240, 580, 60),
        ("5012-BOL", "CORRECTIVO", "Scania Servicio Técnico", "Reparación de caja de cambios", 4600, 2100, 75),
        ("4582-TKR", "CORRECTIVO", "Taller Hidráulico Oriente", "Reparación del sistema hidráulico de la quinta rueda", 4280, 1950, 110),
        ("3901-KLD", "PREVENTIVO", "Taller Mecánico El Trompillo", "Rotación, alineación y sustitución de neumáticos", 2100, 950, 140)]:
    f = str(H - timedelta(days=dias))
    ok(c.post("/api/mantenimiento/ordenes", headers=G if dias > 25 else A, json={
        "vehiculo_id": veh[placa], "tipo": tipo, "taller_proveedor": taller, "descripcion": desc, "fecha_ingreso": f,
        "cierre": {"fecha_salida": f, "costo_repuestos": rep, "costo_mano_obra": mo, "componentes": []}}))

def inicio(v, extra=0):
    odo = ok(c.get(f"/api/viajes/{v['id']}", headers=A))["odometro_actual_tracto"]
    ok(c.post(f"/api/viajes/{v['id']}/lecturas", headers=A, json={"tipo": "INICIO", "lectura": odo}))
    return odo


# Viajes activos para el tablero (programado / en tránsito / en destino)
paso("Viajes activos")
despacho("IASA - Industria Agrícola S.A.", "4582-TKR", "Evans Carrillo", -1, (2000, 500, 1600))
v = despacho("Cargill Bolivia", "3190-FGH", "Ramiro Suárez", 1, (1700, 450, 1600))
odo = inicio(v)
v = despacho("Agro Silex SRL", "5012-BOL", "Daniela Roca", 2, (1200, 300, 1400))
odo = inicio(v)
# Despacho con un semirremolque como unidad única
v = despacho("Granos del Oriente S.A.", "2841-SCR", "José Miguel Vargas", 3, (1000, 250, 1000))
odo = inicio(v)
ok(c.post(f"/api/viajes/{v['id']}/lecturas", headers=A, json={"tipo": "FIN", "lectura": odo + 55}))

# Componentes al límite → alertas UC-19 (directo en BD: simula el desgaste acumulado)
with SessionLocal() as db:
    def gastar(placa, tipo, km_pasado):
        v = db.execute(select(Vehiculo).where(Vehiculo.placa == placa)).scalar_one()
        comp = next((x for x in v.componentes if x.tipo.value == tipo), None)
        if comp is None:
            comp = ComponenteVehiculo(tipo=tipo, nombre="Sistema hidráulico", intervalo_km=40_000)
            v.componentes.append(comp)
        comp.odometro_ultimo_cambio = v.odometro_actual - comp.intervalo_km - km_pasado
    gastar("4582-TKR", "ACEITE_MOTOR", 1420)
    gastar("4582-TKR", "FILTRO_ACEITE", 300)
    gastar("3190-FGH", "FILTRO_AIRE", 180)
    gastar("5012-BOL", "NEUMATICOS", 240)
    gastar("3901-KLD", "SISTEMA_HIDRAULICO", -470)
    gastar("2764-GSP", "ACEITE_MOTOR", -580)
    db.commit()

# Facturación (UC-27): tres viajes facturados, uno cobrado y otro con abono parcial
paso("Facturación")
pend = ok(c.get("/api/facturas/pendientes", headers=C, params={"page_size": 3}))["items"]
for i, v in enumerate(pend):
    liq = ok(c.get(f"/api/liquidaciones/por-viaje/{v['id']}", headers=C))
    nit = ok(c.get(f"/api/clientes/{v['cliente_id']}", headers=C))["nit"]
    f = ok(c.post("/api/facturas", headers=C, json={"viaje_id": v["id"], "numero_factura": f"{1201 + i:06d}", "nit": nit,
                                                    "fecha_emision": str(H), "monto": liq["total_flete_neto"]}))
    if i < 2:
        monto = f["monto"] if i == 0 else round(f["monto"] / 2, 2)
        ok(c.post(f"/api/facturas/{f['id']}/pagos", headers=C, json={"fecha": str(H), "monto": monto,
                                                                     "forma_pago": "TRANSFERENCIA", "referencia": f"TRF-{8840 + i}"}))

# Planilla del mes actual
paso("Planilla del mes")
ok(c.post("/api/planillas/generar", headers=C, json={"anio": H.year, "mes": H.month}))
print("✔ Escenario de demostración cargado")
