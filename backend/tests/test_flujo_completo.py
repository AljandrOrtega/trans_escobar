"""Recorre el ciclo completo: despacho → ruta → boleta → liquidación → factura → planilla → reportes,
verificando las reglas de negocio RN-01..RN-05 en el camino."""
from datetime import timedelta

from app.core.timeutils import hoy
from tests.conftest import login

H = hoy()
FICHA = {"marca": "Volvo", "modelo": "FH16", "color": "Azul", "capacidad_toneladas": 32}
S: dict = {}  # estado compartido entre pasos (las pruebas se ejecutan en orden)


def ok(r, status=200):
    assert r.status_code == status, f"{r.status_code}: {r.text}"
    return r.json()


def err(r, status=422, code=None):
    assert r.status_code == status, f"{r.status_code}: {r.text}"
    if code:
        assert r.json()["code"] == code, r.json()
    return r.json()


def test_login_fallido_queda_en_auditoria(client, gerente):
    err(client.post("/api/auth/login", json={"usuario": "gerente", "password": "mala"}), 401, "CREDENCIALES_INVALIDAS")
    logs = ok(client.get("/api/auditoria", params={"solo_seguridad": True}, headers=gerente))
    assert logs["total"] >= 1


def test_crear_usuarios(client, gerente):
    modulos = {}
    for rol, user in [("ADMINISTRADOR", "admin"), ("CONTADOR", "contador"), ("CHOFER", "chofer1")]:
        u = ok(client.post("/api/usuarios", headers=gerente, json={
            "nombre_completo": f"Usuario {user}", "username": user, "rol": rol, "password": "Clave1234",
            "telefono": "+591 700 000 01"}), 201)
        assert u["telefono"] == "+591 700 000 01"
        modulos[rol] = u["modulos"]
    # Igual que el diseño de UC-02
    assert modulos["ADMINISTRADOR"] == ["Usuarios y roles", "Control de balanza", "Reportes gerenciales", "Mantenimiento"]
    assert modulos["CONTADOR"] == ["Liquidación financiera", "Reportes gerenciales"]
    assert modulos["CHOFER"] == ["Mantenimiento"]
    err(client.post("/api/usuarios", headers=gerente, json={
        "nombre_completo": "Dup", "username": "admin", "rol": "CONTADOR", "password": "Clave1234"}), 409)
    S["admin"] = login(client, "admin", "Clave1234")
    S["contador"] = login(client, "contador", "Clave1234")
    S["chofer"] = login(client, "chofer1", "Clave1234")
    me = ok(client.get("/api/auth/me", headers=S["chofer"]))
    assert me["permisos"] == ["portal_chofer"]


def test_permisos_por_rol(client):
    err(client.get("/api/vehiculos", headers=S["chofer"]), 403)
    err(client.get("/api/reportes/dashboard/financiero", headers=S["contador"]), 403)
    err(client.post("/api/usuarios", headers=S["admin"], json={
        "nombre_completo": "Otro gerente", "username": "gerente2", "rol": "GERENTE", "password": "Clave1234"}), 403)
    err(client.get("/api/vehiculos"), 401)


def test_catalogos(client):
    a, c = S["admin"], S["contador"]
    S["cliente"] = ok(client.post("/api/clientes", headers=a, json={"razon_social": "Granos SA", "nit": "1020304"}), 201)
    err(client.post("/api/clientes", headers=a, json={"razon_social": "Otro", "nit": "1020304"}), 409, "NIT_DUPLICADO")
    err(client.post("/api/clientes", headers=a, json={"razon_social": "Otro", "nit": "12AB45"}), 422, "VALIDACION")
    S["ruta"] = ok(client.post("/api/rutas", headers=a, json={"origen": "San Julián", "destino": "Santa Cruz",
                                                               "distancia_km": 150}), 201)
    S["soya"] = next(p for p in ok(client.get("/api/productos", headers=a)) if p["nombre"] == "Soya")
    S["tracto"] = ok(client.post("/api/vehiculos", headers=a, json={
        **FICHA, "placa": "2345 abc", "tipo": "TRACTOCAMION", "odometro_actual": 100000}), 201)
    assert S["tracto"]["placa"] == "2345ABC" and len(S["tracto"]["componentes"]) == 6
    err(client.post("/api/vehiculos", headers=a, json={**FICHA, "placa": "2345-ABC", "tipo": "TRACTOCAMION"}),
        409, "RN-03")
    err(client.post("/api/vehiculos", headers=a, json={"placa": "1111AAA", "tipo": "TRACTOCAMION"}), 422, "VALIDACION")
    S["semi"] = ok(client.post("/api/vehiculos", headers=a, json={**FICHA, "placa": "SR-1", "tipo": "SEMIRREMOLQUE"}), 201)
    S["tracto2"] = ok(client.post("/api/vehiculos", headers=a, json={
        **FICHA, "placa": "9999XYZ", "tipo": "TRACTOCAMION", "odometro_actual": 5000}), 201)
    taller = ok(client.post("/api/vehiculos", headers=a, json={
        **FICHA, "placa": "7777TLL", "tipo": "TRACTOCAMION", "estado": "EN_TALLER"}), 201)
    assert taller["estado"] == "EN_TALLER"
    err(client.post("/api/vehiculos", headers=a, json={**FICHA, "placa": "7778TLL", "tipo": "TRACTOCAMION",
                                                        "estado": "EN_VIAJE"}), 422)
    assert ok(client.get("/api/vehiculos/resumen", headers=a)) == {
        "total": 4, "disponibles": 3, "en_viaje": 0, "en_taller": 1, "fuera_de_servicio": 0}
    ok(client.patch(f"/api/vehiculos/{taller['id']}", headers=a, json={"activo": False}))

    chofer_user = ok(client.get("/api/usuarios", headers=a, params={"q": "chofer1"}))["items"][0]
    base = {"licencia_numero": "LIC-001", "licencia_categoria": "C",
            "sueldo_base": 3000, "comision_porcentaje": 8}
    err(client.post("/api/conductores", headers=a, json={**base, "nombre_completo": "Vencido Pérez", "ci": "1112223",
                                                          "licencia_vencimiento": str(H - timedelta(days=1))}), 422, "RN-02")
    S["conductor"] = ok(client.post("/api/conductores", headers=a, json={
        **base, "nombre_completo": "Juan Pérez", "ci": "5544332", "usuario_id": chofer_user["id"],
        "licencia_vencimiento": str(H + timedelta(days=365))}), 201)
    assert S["conductor"]["disponibilidad"] == "LIBRE"
    S["conductor2"] = ok(client.post("/api/conductores", headers=a, json={
        **base, "nombre_completo": "Pedro Gutiérrez", "ci": "6655443", "licencia_vencimiento": str(H + timedelta(days=10))}), 201)
    assert S["conductor2"]["disponibilidad"] == "POR_VENCER"
    assert ok(client.get("/api/conductores/resumen", headers=a)) == {
        "total": 2, "habilitados": 1, "por_vencer": 1, "bloqueados": 0, "en_viaje": 0}

    # Tarifa general y específica de ruta (la específica gana en UC-12)
    ok(client.post("/api/tarifas", headers=c, json={"cliente_id": S["cliente"]["id"], "producto_id": S["soya"]["id"],
                                                    "precio_tonelada": 100, "vigente_desde": str(H - timedelta(days=60))}), 201)
    S["tarifa"] = ok(client.post("/api/tarifas", headers=c, json={
        "cliente_id": S["cliente"]["id"], "producto_id": S["soya"]["id"], "ruta_id": S["ruta"]["id"],
        "precio_tonelada": 200, "vigente_desde": str(H - timedelta(days=60))}), 201)
    err(client.post("/api/tarifas", headers=c, json={
        "cliente_id": S["cliente"]["id"], "producto_id": S["soya"]["id"], "ruta_id": S["ruta"]["id"],
        "precio_tonelada": 250, "vigente_desde": str(H)}), 409, "TARIFA_DUPLICADA")


def _despacho(**kw):
    base = {"cliente_id": S["cliente"]["id"], "producto_id": S["soya"]["id"], "ruta_id": S["ruta"]["id"],
            "tractocamion_id": S["tracto"]["id"],
            "conductor_id": S["conductor"]["id"], "fecha_salida_programada": str(H),
            "fondos": [{"concepto": "VIATICOS", "monto": 500}, {"concepto": "PEAJES", "monto": 200},
                       {"concepto": "COMBUSTIBLE", "monto": 300, "forma_entrega": "VALE"}]}
    base.update(kw)
    return base


def test_programar_viaje_y_reglas(client):
    a = S["admin"]
    # Un viaje lleva una sola unidad: tractocamión o semirremolque, nunca ambos
    err(client.post("/api/viajes", headers=a, json=_despacho(semirremolque_id=S["semi"]["id"])), 422, "UNA_UNIDAD")
    solo_semi = ok(client.post("/api/viajes", headers=a, json=_despacho(tractocamion_id=S["semi"]["id"])), 201)
    assert solo_semi["tractocamion_placa"] == "SR-1" and solo_semi["semirremolque_placa"] is None
    ok(client.post(f"/api/viajes/{solo_semi['id']}/anular", headers=a, json={"motivo": "Prueba de unidad única"}))
    assert ok(client.get(f"/api/vehiculos/{S['semi']['id']}", headers=a))["estado"] == "DISPONIBLE"

    v = ok(client.post("/api/viajes", headers=a, json=_despacho()), 201)
    assert v["estado"] == "PROGRAMADO" and v["codigo"].startswith("OD-") and v["total_fondos"] == 1000
    S["viaje"] = v
    assert ok(client.get(f"/api/vehiculos/{S['tracto']['id']}", headers=a))["estado"] == "EN_VIAJE"
    # RN-01: el mismo camión no puede salir en otro viaje
    err(client.post("/api/viajes", headers=a, json=_despacho(conductor_id=S["conductor2"]["id"])), 422, "RN-01")
    # RN-02: el chofer ya tiene un viaje activo
    err(client.post("/api/viajes", headers=a, json=_despacho(tractocamion_id=S["tracto2"]["id"],
                                                              semirremolque_id=None)), 422, "RN-02")
    # Filtros de planilla (UC-11)
    res = ok(client.get("/api/viajes", headers=a, params={"placa": "2345", "estado": ["PROGRAMADO"]}))
    assert res["total"] == 1
    assert ok(client.get("/api/viajes", headers=a, params={"origen": "Cochabamba"}))["total"] == 0


def test_chofer_en_ruta(client):
    ch, vid = S["chofer"], S["viaje"]["id"]
    activo = ok(client.get("/api/mi/viaje-activo", headers=ch))
    assert activo["id"] == vid and len(activo["fondos"]) == 3
    err(client.post(f"/api/viajes/{vid}/lecturas", headers=ch, json={"tipo": "INICIO", "lectura": 99000}),
        422, "ODOMETRO_INVALIDO")
    r = ok(client.post(f"/api/viajes/{vid}/lecturas", headers=ch, json={"tipo": "INICIO", "lectura": 100010}))
    assert r["viaje"]["estado"] == "EN_TRANSITO"
    ok(client.post(f"/api/viajes/{vid}/incidencias", headers=ch, json={"tipo": "Control policial",
                                                                        "descripcion": "Demora 1h"}), 201)
    r = ok(client.post(f"/api/viajes/{vid}/lecturas", headers=ch, json={"tipo": "FIN", "lectura": 100170}))
    assert r["viaje"]["estado"] == "CARGA_ENTREGADA" and r["viaje"]["fecha_entrega"]
    # Otro chofer no puede operar este viaje
    err(client.get("/api/mi/viaje-activo", headers=S["admin"]), 403)


def test_gastos_de_ruta(client):
    c, vid = S["contador"], S["viaje"]["id"]
    ok(client.post("/api/gastos", headers=c, json={"viaje_id": vid, "categoria": "COMBUSTIBLE", "monto": 300,
                                                   "litros": 80, "fecha": str(H)}), 201)
    ok(client.post("/api/gastos", headers=c, json={"viaje_id": vid, "categoria": "PEAJES", "monto": 200,
                                                   "fecha": str(H)}), 201)
    ok(client.post("/api/gastos", headers=c, json={"viaje_id": vid, "categoria": "ALIMENTACION", "monto": 400,
                                                   "fecha": str(H)}), 201)
    # gasto pagado por la empresa (no entra en la conciliación del chofer)
    ok(client.post("/api/gastos", headers=c, json={"viaje_id": vid, "categoria": "EMERGENCIA_RUTA", "monto": 100,
                                                   "fecha": str(H), "pagado_con_fondos": False}), 201)
    err(client.post("/api/gastos", headers=c, json={"categoria": "OTRO", "monto": 10, "fecha": str(H)}), 422)


def test_boleta_de_descarga(client):
    c, vid = S["contador"], S["viaje"]["id"]
    err(client.post(f"/api/viajes/{vid}/boleta", headers=c, json={
        "numero_boleta": "B-1", "fecha_emision": str(H - timedelta(days=45)), "peso_bruto_kg": 45000,
        "tara_kg": 15000}), 422, "RN-05")  # más de 30 días
    err(client.post(f"/api/viajes/{vid}/boleta", headers=c, json={
        "numero_boleta": "B-1", "fecha_emision": str(H), "peso_bruto_kg": 15000, "tara_kg": 45000}), 422, "VALIDACION")
    v = ok(client.post(f"/api/viajes/{vid}/boleta", headers=c, json={
        "numero_boleta": "B-1", "fecha_emision": str(H), "peso_bruto_kg": 45000, "tara_kg": 15000}), 201)
    assert v["estado"] == "COMPLETADO" and v["boleta"]["peso_neto_kg"] == 30000 and v["distancia_km"] == 160
    tracto = ok(client.get(f"/api/vehiculos/{S['tracto']['id']}", headers=c))
    semi = ok(client.get(f"/api/vehiculos/{S['semi']['id']}", headers=c))
    assert tracto["estado"] == "DISPONIBLE" and tracto["odometro_actual"] == 100170
    # El viaje llevó solo el tractocamión (unidad única): el semirremolque no suma kilometraje
    assert semi["estado"] == "DISPONIBLE" and semi["odometro_actual"] == 0


def test_liquidacion(client, gerente):
    c, vid = S["contador"], S["viaje"]["id"]
    body = {"viaje_id": vid, "descuento_merma": 100, "retenciones": 200}
    p = ok(client.post("/api/liquidaciones/preview", headers=c, json=body))
    assert p["subtotal_flete"] == 6000          # 30 t × 200 (tarifa de la ruta)
    assert p["total_flete_neto"] == 5700
    assert p["total_fondos_entregados"] == 1000 and p["total_gastos_rendidos"] == 900
    assert p["saldo_conductor"] == 100 and p["regularizacion_saldo"] == "PLANILLA"
    assert p["comision_conductor"] == 456       # 8 % de 5700
    assert p["total_gastos_viaje"] == 1000
    assert p["utilidad_viaje"] == 5700 - 1000 - 456
    liq = ok(client.post("/api/liquidaciones", headers=c, json=body), 201)
    assert liq["estado"] == "BORRADOR"
    liq = ok(client.post(f"/api/liquidaciones/{liq['id']}/cerrar", headers=c))
    assert liq["estado"] == "CERRADA"
    S["liq"] = liq
    err(client.put(f"/api/liquidaciones/{liq['id']}", headers=c, json={"descuento_merma": 0}), 422, "LIQUIDACION_CERRADA")
    err(client.post("/api/gastos", headers=c, json={"viaje_id": vid, "categoria": "OTRO", "monto": 5,
                                                    "fecha": str(H)}), 422, "RN-05")
    err(client.post(f"/api/liquidaciones/{liq['id']}/reabrir", headers=c, json={"motivo": "error de merma"}), 403)
    r = client.get(f"/api/liquidaciones/{liq['id']}/pdf", headers=c)
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content[:4] == b"%PDF"


def test_facturacion_y_cobros(client):
    c, vid = S["contador"], S["viaje"]["id"]
    assert ok(client.get("/api/facturas/pendientes", headers=c))["total"] == 1
    base = {"viaje_id": vid, "numero_factura": "F-001", "fecha_emision": str(H)}
    err(client.post("/api/facturas", headers=c, json={**base, "nit": "999999", "monto": 5700}), 422)
    err(client.post("/api/facturas", headers=c, json={**base, "nit": "1020304", "monto": 5000}), 422)
    f = ok(client.post("/api/facturas", headers=c, json={**base, "nit": "1020304", "monto": 5700}), 201)
    f = ok(client.post(f"/api/facturas/{f['id']}/pagos", headers=c, json={
        "fecha": str(H), "monto": 2000, "forma_pago": "TRANSFERENCIA"}), 201)
    assert f["estado"] == "PARCIAL" and f["saldo_pendiente"] == 3700
    err(client.post(f"/api/facturas/{f['id']}/pagos", headers=c, json={
        "fecha": str(H), "monto": 5000, "forma_pago": "EFECTIVO"}), 422)
    cxc = ok(client.get("/api/reportes/cuentas-por-cobrar", headers=c))
    assert cxc[0]["total"] == 3700 and cxc[0]["d0_30"] == 3700
    f = ok(client.post(f"/api/facturas/{f['id']}/pagos", headers=c, json={
        "fecha": str(H), "monto": 3700, "forma_pago": "EFECTIVO"}), 201)
    assert f["estado"] == "CANCELADA" and f["fecha_cancelacion"] == str(H) and len(f["pagos"]) == 2


def test_planilla_de_sueldos(client, gerente):
    c = S["contador"]
    p = ok(client.post("/api/planillas/generar", headers=c, json={"anio": H.year, "mes": H.month}))
    juan = next(d for d in p["detalles"] if d["conductor_id"] == S["conductor"]["id"])
    assert juan["cantidad_viajes"] == 1 and juan["comisiones"] == 456 and juan["ajuste_viaticos"] == -100
    assert juan["liquido_pagable"] == 3000 + 456 - 100
    p = ok(client.patch(f"/api/planillas/{p['id']}/detalles/{juan['id']}", headers=c,
                        json={"bonificaciones": 200, "observaciones": "Bono puntualidad"}))
    juan = next(d for d in p["detalles"] if d["conductor_id"] == S["conductor"]["id"])
    assert juan["liquido_pagable"] == 3556
    # Regenerar conserva el ajuste manual
    p = ok(client.post("/api/planillas/generar", headers=c, json={"anio": H.year, "mes": H.month}))
    assert next(d for d in p["detalles"] if d["conductor_id"] == S["conductor"]["id"])["bonificaciones"] == 200
    p = ok(client.post(f"/api/planillas/{p['id']}/aprobar", headers=c))
    assert p["estado"] == "PENDIENTE_PAGO"
    err(client.post(f"/api/planillas/{p['id']}/pagar", headers=c), 403)
    assert ok(client.post(f"/api/planillas/{p['id']}/pagar", headers=gerente))["estado"] == "PAGADA"
    r = client.get(f"/api/planillas/{p['id']}/exportar", headers=c, params={"formato": "xlsx"})
    assert r.status_code == 200 and r.content[:2] == b"PK"


def test_mantenimiento_rn04(client):
    a = S["admin"]
    t = ok(client.get(f"/api/vehiculos/{S['tracto2']['id']}", headers=a))
    aceite = next(c for c in t["componentes"] if c["tipo"] == "ACEITE_MOTOR")
    # Una OT correctiva con lectura alta: el aceite cumple su ciclo
    ot = ok(client.post("/api/mantenimiento/ordenes", headers=a, json={
        "vehiculo_id": t["id"], "tipo": "CORRECTIVO", "taller_proveedor": "Taller Norte",
        "descripcion": "Cambio de luces", "fecha_ingreso": str(H), "odometro": 16000}), 201)
    ok(client.post(f"/api/mantenimiento/ordenes/{ot['id']}/cerrar", headers=a, json={
        "costo_repuestos": 150, "costo_mano_obra": 50}))
    t = ok(client.get(f"/api/vehiculos/{t['id']}", headers=a))
    assert t["estado"] == "MANTENIMIENTO_PENDIENTE"
    alertas = ok(client.get("/api/mantenimiento/alertas", headers=a))
    assert any(x["placa"] == "9999XYZ" and x["nivel"] == "VENCIDO" for x in alertas)
    err(client.post("/api/viajes", headers=a, json=_despacho(tractocamion_id=t["id"], semirremolque_id=None,
                                                              conductor_id=S["conductor2"]["id"])), 422, "RN-04")
    err(client.post(f"/api/vehiculos/{t['id']}/estado", headers=a, json={"estado": "DISPONIBLE"}), 422, "RN-04")
    # Mantenimiento preventivo: sustituye todos los componentes vencidos (UC-24)
    vencidos = [c["id"] for c in t["componentes"] if c["nivel_alerta"] == "VENCIDO"]
    assert aceite["id"] in vencidos
    ot = ok(client.post("/api/mantenimiento/ordenes", headers=a, json={
        "vehiculo_id": t["id"], "tipo": "PREVENTIVO", "taller_proveedor": "Taller Norte",
        "descripcion": "Servicio 10.000 km", "fecha_ingreso": str(H),
        "cierre": {"costo_repuestos": 800, "costo_mano_obra": 200,
                   "componentes": [{"componente_id": i} for i in vencidos]}}), 201)
    assert ot["estado"] == "CERRADA" and ot["costo_total"] == 1000
    t = ok(client.get(f"/api/vehiculos/{t['id']}", headers=a))
    assert t["estado"] == "DISPONIBLE"
    assert all(c["nivel_alerta"] == "OK" for c in t["componentes"] if c["id"] in vencidos)
    costos = ok(client.get("/api/mantenimiento/costos", headers=a, params={"vehiculo_id": t["id"]}))
    assert costos[0]["costo_total"] == 1200 and costos[0]["costo_preventivo"] == 1000
    # Componente que no pertenece a la unidad → UC-24 E1
    ot = ok(client.post("/api/mantenimiento/ordenes", headers=a, json={
        "vehiculo_id": t["id"], "tipo": "CORRECTIVO", "taller_proveedor": "Taller Sur", "descripcion": "Prueba",
        "fecha_ingreso": str(H)}), 201)
    otro = S["semi"]["componentes"][0]["id"]
    err(client.post(f"/api/mantenimiento/ordenes/{ot['id']}/cerrar", headers=a, json={
        "costo_repuestos": 0, "costo_mano_obra": 0, "componentes": [{"componente_id": otro}]}), 422,
        "COMPONENTE_NO_VINCULADO")


def test_reportes_gerencia(client, gerente):
    d = ok(client.get("/api/reportes/dashboard/financiero", headers=gerente))
    assert d["kpis"]["ingresos"] == 5700 and len(d["serie_mensual"]) == 6
    c = ok(client.get("/api/reportes/rentabilidad/consolidado", headers=gerente))
    # 5700 − gastos 1000 − mantenimiento 1200 − planilla (3000+456+200 de Juan, 3000 de Pedro)
    assert c["egresos"] == 1000 + 1200 + 3656 + 3000
    assert ok(client.get("/api/reportes/rentabilidad/clientes", headers=gerente))[0]["viajes"] == 1
    assert ok(client.get("/api/reportes/rentabilidad/unidades", headers=gerente))
    comb = ok(client.get("/api/reportes/combustible", headers=gerente))
    assert next(x for x in comb if x["placa"] == "2345ABC")["km_por_litro"] == 2.0
    assert ok(client.get("/api/reportes/libro-ventas", headers=S["contador"]))[0]["pagado"] == 5700
    al = ok(client.get("/api/reportes/alertas", headers=S["admin"]))
    assert "margen_bajo" not in al and any(x["conductor"] == "Pedro Gutiérrez" for x in al["licencias"])
    op = ok(client.get("/api/reportes/dashboard/operativo", headers=S["admin"]))
    assert op["flota_por_estado"]["DISPONIBLE"] >= 2
    r = client.get("/api/viajes/exportar", headers=S["admin"], params={"formato": "pdf"})
    assert r.status_code == 200 and r.content[:4] == b"%PDF"


def test_cierre_de_periodo_rn05(client, gerente):
    c = S["contador"]
    mes_ant = H.replace(day=1) - timedelta(days=1)
    ok(client.post(f"/api/periodos/{mes_ant.year}/{mes_ant.month}/cerrar", headers=c))
    v = ok(client.get("/api/periodos/validar-fecha", headers=c, params={"fecha": str(mes_ant)}))
    assert v["valida"] is False and "cerrado" in v["motivo"]
    err(client.post("/api/gastos", headers=c, json={"vehiculo_id": S["tracto"]["id"], "categoria": "OTRO",
                                                    "monto": 10, "fecha": str(mes_ant)}), 422, "RN-05")
    err(client.post(f"/api/periodos/{H.year}/{H.month}/cerrar", headers=c), 422)  # mes en curso
    ok(client.post(f"/api/periodos/{mes_ant.year}/{mes_ant.month}/reabrir", headers=gerente,
                   json={"motivo": "Corrección autorizada"}))


def test_reasignacion_y_anulacion(client):
    a = S["admin"]
    v = ok(client.post("/api/viajes", headers=a, json=_despacho(fondos=[])), 201)
    v = ok(client.patch(f"/api/viajes/{v['id']}", headers=a, json={"conductor_id": S["conductor2"]["id"]}))
    assert v["conductor_id"] == S["conductor2"]["id"]
    v = ok(client.post(f"/api/viajes/{v['id']}/anular", headers=a, json={"motivo": "Cliente canceló"}))
    assert v["estado"] == "ANULADO"
    assert ok(client.get(f"/api/vehiculos/{S['tracto']['id']}", headers=a))["estado"] == "DISPONIBLE"


def test_auditoria(client, gerente):
    logs = ok(client.get("/api/auditoria", headers=gerente, params={"modulo": "liquidaciones"}))
    acciones = {x["accion"] for x in logs["items"]}
    assert {"CREAR", "CERRAR"} <= acciones


def test_pantallas_fase4(client, gerente):
    """Endpoints agregados para los diseños de UC-05, UC-06, UC-13/14, UC-19, UC-22 y UC-23."""
    a, c = S["admin"], S["contador"]
    # UC-05: alta comercial en una transacción (crea la ruta si no existe)
    alta = {"razon_social": "Agro Silex SRL", "nit": "3849201021", "telefono": "+591 345 10982",
            "direccion": "Av. Banzer Km 9", "producto_id": S["soya"]["id"], "precio_tonelada": 42.5,
            "origen": "Cuatro Cañadas", "destino": "Puerto Quijarro", "vigente_desde": str(H)}
    cli = ok(client.post("/api/clientes/alta-comercial", headers=a, json=alta), 201)
    assert cli["tarifa_principal"]["ruta_origen"] == "Cuatro Cañadas" and cli["tarifa_principal"]["precio_tonelada"] == 42.5
    err(client.post("/api/clientes/alta-comercial", headers=a, json=alta), 409, "NIT_DUPLICADO")
    lista = ok(client.get("/api/clientes", headers=a, params={"producto_id": S["soya"]["id"]}))
    assert any(x["id"] == cli["id"] for x in lista["items"])
    res = ok(client.get("/api/clientes/resumen", headers=a))
    assert res["activos"] >= 2 and res["tarifas_vigentes"] >= 1
    # UC-06: despacho con ruta por texto y código OD-AAMMDD-NNN
    d = _despacho(fondos=[])
    d.pop("ruta_id")
    v = ok(client.post("/api/viajes", headers=a, json={**d, "cliente_id": cli["id"], "origen": "Cuatro Cañadas",
                                                       "destino": "Puerto Quijarro"}), 201)
    assert v["codigo"] == f"OD-{H:%y%m%d}-{v['id']:03d}" and v["origen"] == "Cuatro Cañadas"
    assert v["odometro_actual_tracto"] is not None
    pl = ok(client.get("/api/viajes", headers=gerente, params={"buscar": S["tracto"]["placa"]}))
    assert pl["total"] >= 1 and "toneladas_total" in pl
    ok(client.post(f"/api/viajes/{v['id']}/anular", headers=a, json={"motivo": "Prueba"}))
    # UC-07: "Guardar Boleta y Pasar a Liquidación" deja la hoja en borrador
    v2 = ok(client.post("/api/viajes", headers=a, json={**d, "cliente_id": cli["id"], "origen": "Cuatro Cañadas",
                                                        "destino": "Puerto Quijarro"}), 201)
    ok(client.post(f"/api/viajes/{v2['id']}/lecturas", headers=a, json={"tipo": "INICIO", "lectura": v2["odometro_actual_tracto"]}))
    ok(client.post(f"/api/viajes/{v2['id']}/boleta", headers=c, json={
        "numero_boleta": "BOL-434", "fecha_emision": str(H), "peso_bruto_kg": 43000, "tara_kg": 22840,
        "odometro_final": v2["odometro_actual_tracto"] + 620, "descuento_merma": 0}), 201)
    liq = ok(client.get(f"/api/liquidaciones/por-viaje/{v2['id']}", headers=c))
    assert liq["estado"] == "BORRADOR" and liq["subtotal_flete"] == 20.16 * 42.5
    # UC-13/14: gasto en USD convertido con el T.C. vigente
    ok(client.post("/api/tipos-cambio", headers=c, json={"moneda": "USD", "valor": 6.96}), 201)
    g = ok(client.post("/api/gastos", headers=c, json={"vehiculo_id": S["tracto"]["id"], "categoria": "PEAJES",
                                                        "monto": 65, "moneda": "USD"}), 201)
    assert g["monto"] == 452.4 and g["monto_original"] == 65 and g["estado"] == "REGISTRADO"
    r = ok(client.get("/api/gastos/resumen", headers=c))
    assert r["tipo_cambio_usd"] == 6.96 and r["peajes_viaticos"] >= 452.4
    # UC-19: alertas enriquecidas + resumen
    al = ok(client.get("/api/mantenimiento/alertas", headers=a))
    if al:
        assert al[0]["servicio_recomendado"] and "km_umbral" in al[0]
    assert set(ok(client.get("/api/mantenimiento/alertas/resumen", headers=a))) == {"criticas", "proximas", "seguras"}
    # UC-22: filtros y PDF ejecutivo
    k = ok(client.get("/api/reportes/rentabilidad/consolidado", headers=gerente,
                      params={"vehiculo_id": S["tracto"]["id"], "desde": str(H.replace(day=1))}))
    assert k["ingresos"] >= 0
    r = client.get("/api/reportes/rentabilidad/ejecutivo.pdf", headers=gerente)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    # UC-23: nombre del usuario y pestañas
    ops = ok(client.get("/api/auditoria", headers=gerente, params={"categoria": "operaciones"}))
    assert ops["items"][0]["usuario_nombre"] and all(x["accion"] not in ("LOGIN", "LOGIN_FALLIDO") for x in ops["items"])
    seg = ok(client.get("/api/auditoria", headers=gerente, params={"categoria": "seguridad"}))
    assert all(x["accion"] in ("LOGIN", "LOGIN_FALLIDO") for x in seg["items"])
    assert "clientes" in ok(client.get("/api/auditoria/modulos", headers=gerente))
