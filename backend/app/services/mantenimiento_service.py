"""UC-19 Alertas, UC-20 Orden de trabajo, UC-21 Costo por unidad, UC-24 Reinicio de contadores."""
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload, selectinload

from app.core.formato import bs
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.timeutils import hoy
from app.models import OrdenTrabajo, OrdenTrabajoComponente, Vehiculo
from app.models.enums import (
    TIPOS_MOTORIZADOS,
    AccionAuditoria,
    AccionComponente,
    EstadoOrdenTrabajo,
    EstadoVehiculo,
    TipoLectura,
    TipoMantenimiento,
)
from app.repositories.base import ilike, paginate
from app.schemas.mantenimiento import CierreOrdenIn, OrdenTrabajoCreate
from app.services import (
    flota_service,
    odometro_service,
    parametro_service,
    periodo_service,
)
from app.services.auditoria_service import auditar, snapshot

MOD = "mantenimiento"


def _cargar():
    return (joinedload(OrdenTrabajo.vehiculo),
            selectinload(OrdenTrabajo.componentes).joinedload(OrdenTrabajoComponente.componente))


def obtener(ctx, orden_id: int, for_update: bool = False) -> OrdenTrabajo:
    if for_update:
        ctx.db.execute(select(OrdenTrabajo.id).where(OrdenTrabajo.id == orden_id).with_for_update())
    ot = ctx.db.execute(select(OrdenTrabajo).options(*_cargar()).where(OrdenTrabajo.id == orden_id)
                        ).unique().scalar_one_or_none()
    if ot is None:
        raise NotFoundError("Orden de trabajo no encontrada")
    return ot


def crear(ctx, data: OrdenTrabajoCreate) -> OrdenTrabajo:
    v = flota_service.obtener(ctx.db, data.vehiculo_id)
    ctx.db.execute(select(Vehiculo.id).where(Vehiculo.id == v.id).with_for_update())
    if v.estado == EstadoVehiculo.EN_VIAJE:
        raise BusinessRuleError(f"La unidad {v.placa} está en viaje; registre la OT al concluir el viaje", code="RN-01")
    if data.fecha_ingreso > hoy():
        raise BusinessRuleError("La fecha de ingreso no puede ser futura")
    if data.odometro is not None and v.tipo in TIPOS_MOTORIZADOS and data.odometro != v.odometro_actual:
        odometro_service.registrar_lectura(ctx, v, data.odometro, TipoLectura.TALLER)
    ot = OrdenTrabajo(vehiculo_id=v.id, tipo=data.tipo, taller_proveedor=data.taller_proveedor.strip(),
                      descripcion=data.descripcion, fecha_ingreso=data.fecha_ingreso,
                      odometro=data.odometro if data.odometro is not None else v.odometro_actual,
                      estado=EstadoOrdenTrabajo.ABIERTA, registrado_por_id=ctx.usuario.id)
    ctx.db.add(ot)
    ctx.db.flush()
    ot.codigo = f"OT-{data.fecha_ingreso.year}-{ot.id:05d}"
    v.estado = EstadoVehiculo.EN_TALLER
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="orden_trabajo", entidad_id=ot.id, despues=snapshot(ot),
            descripcion=f"Ingreso a taller de {v.placa} ({ot.codigo})")
    if data.cierre:
        return cerrar(ctx, ot.id, data.cierre)
    return obtener(ctx, ot.id)


def cerrar(ctx, orden_id: int, data: CierreOrdenIn) -> OrdenTrabajo:
    ot = obtener(ctx, orden_id, for_update=True)
    if ot.estado == EstadoOrdenTrabajo.CERRADA:
        raise BusinessRuleError("La orden de trabajo ya está cerrada")
    fecha_salida = data.fecha_salida or hoy()
    if fecha_salida < ot.fecha_ingreso:
        raise BusinessRuleError("La fecha de salida no puede ser anterior al ingreso")
    periodo_service.validar_fecha(ctx, fecha_salida)
    v = flota_service.obtener(ctx.db, ot.vehiculo_id)

    # include UC-24: reinicio de contadores de los componentes sustituidos
    propios = {c.id: c for c in v.componentes}
    for item in data.componentes:
        comp = propios.get(item.componente_id)
        if comp is None:
            raise BusinessRuleError("El componente seleccionado no está vinculado a la ficha del vehículo; "
                                    "asócielo al catálogo de la unidad para su seguimiento", code="COMPONENTE_NO_VINCULADO")
        uso = comp.km_uso(v.odometro_actual)
        if item.accion == AccionComponente.SUSTITUCION:
            comp.odometro_ultimo_cambio = v.odometro_actual
            comp.fecha_ultimo_cambio = fecha_salida
        ot.componentes.append(OrdenTrabajoComponente(componente_id=comp.id, accion=item.accion, km_uso_al_cambio=uso))

    antes = snapshot(ot)
    ot.costo_repuestos = data.costo_repuestos
    ot.costo_mano_obra = data.costo_mano_obra
    ot.numero_factura_taller = data.numero_factura_taller
    if data.descripcion:
        ot.descripcion = data.descripcion
    ot.fecha_salida = fecha_salida
    ot.estado = EstadoOrdenTrabajo.CERRADA
    ctx.db.flush()
    # RN-01: el camión vuelve a 'Disponible' (o queda pendiente si aún tiene componentes vencidos / otra OT)
    v.estado = flota_service.estado_tras_liberar(ctx.db, v)
    auditar(ctx, MOD, AccionAuditoria.CERRAR, entidad="orden_trabajo", entidad_id=ot.id, antes=antes,
            despues=snapshot(ot), descripcion=f"Cierre {ot.codigo}: {bs(ot.costo_total)}; unidad {v.estado.value}")
    ctx.db.expire(ot)
    return obtener(ctx, ot.id)


def listar(ctx, *, vehiculo_id, tipo, estado, proveedor, fecha_desde, fecha_hasta, page, page_size) -> dict:
    stmt = select(OrdenTrabajo).options(*_cargar()).order_by(OrdenTrabajo.fecha_ingreso.desc(), OrdenTrabajo.id.desc())
    if vehiculo_id:
        stmt = stmt.where(OrdenTrabajo.vehiculo_id == vehiculo_id)
    if tipo:
        stmt = stmt.where(OrdenTrabajo.tipo == tipo)
    if estado:
        stmt = stmt.where(OrdenTrabajo.estado == estado)
    if proveedor:
        stmt = stmt.where(OrdenTrabajo.taller_proveedor.ilike(ilike(proveedor)))
    if fecha_desde:
        stmt = stmt.where(OrdenTrabajo.fecha_ingreso >= fecha_desde)
    if fecha_hasta:
        stmt = stmt.where(OrdenTrabajo.fecha_ingreso <= fecha_hasta)
    return paginate(ctx.db, stmt, page, page_size)


SERVICIO_POR_TIPO = {"ACEITE_MOTOR": "Cambio de aceite", "FILTRO_ACEITE": "Filtros", "FILTRO_AIRE": "Filtros",
                     "FILTRO_COMBUSTIBLE": "Filtros", "NEUMATICOS": "Neumáticos", "FRENOS": "Frenos",
                     "SISTEMA_HIDRAULICO": "Sistema Hidráulico", "OTRO": "Revisión general"}


def _ultimos_servicios(ctx, ids: list[int]) -> dict[int, dict]:
    if not ids:
        return {}
    rn = func.row_number().over(partition_by=OrdenTrabajo.vehiculo_id,
                                order_by=(OrdenTrabajo.fecha_salida.desc(), OrdenTrabajo.id.desc())).label("rn")
    sub = (select(OrdenTrabajo.vehiculo_id, OrdenTrabajo.id, OrdenTrabajo.codigo, OrdenTrabajo.fecha_salida,
                  OrdenTrabajo.odometro, rn)
           .where(OrdenTrabajo.vehiculo_id.in_(ids), OrdenTrabajo.estado == EstadoOrdenTrabajo.CERRADA).subquery())
    return {r.vehiculo_id: {"orden_id": r.id, "codigo": r.codigo, "fecha": r.fecha_salida, "odometro": r.odometro}
            for r in ctx.db.execute(select(sub).where(sub.c.rn == 1))}


def resumen_alertas(ctx) -> dict:
    lista = alertas(ctx)
    activos = ctx.db.execute(select(func.count(Vehiculo.id)).where(
        Vehiculo.activo.is_(True), Vehiculo.tipo.in_(TIPOS_MOTORIZADOS))).scalar_one()
    criticas = sum(1 for a in lista if a["nivel"] == "VENCIDO")
    proximas = len(lista) - criticas
    motorizados_con_alerta = sum(1 for a in lista if a["tipo_vehiculo"] in {t.value for t in TIPOS_MOTORIZADOS})
    return {"criticas": criticas, "proximas": proximas, "seguras": max(activos - motorizados_con_alerta, 0)}


def alertas(ctx, tipo_componente: str | None = None, q: str | None = None) -> list[dict]:
    """UC-19: unidades con componentes próximos o vencidos."""
    umbral = parametro_service.obtener_int(ctx.db, "PORCENTAJE_ALERTA_MANTENIMIENTO")
    stmt = select(Vehiculo).options(selectinload(Vehiculo.componentes)).where(Vehiculo.activo.is_(True))
    if q:
        stmt = stmt.where(func.replace(Vehiculo.placa, "-", "").ilike(ilike(q.replace("-", ""))))
    vehiculos = ctx.db.execute(stmt.order_by(Vehiculo.placa)).scalars().all()
    ultimos = _ultimos_servicios(ctx, [v.id for v in vehiculos])
    out = []
    for v in vehiculos:
        comps = []
        for c in v.componentes:
            if not c.activo or (tipo_componente and c.tipo.value != tipo_componente):
                continue
            ev = flota_service.evaluar_componente(c, v.odometro_actual, umbral)
            if ev["nivel_alerta"] != "OK":
                comps.append({"componente_id": c.id, "componente": c.nombre, "tipo": c.tipo.value,
                              "intervalo_km": c.intervalo_km, "km_uso": ev["km_uso"],
                              "km_restantes": ev["km_restantes"], "porcentaje_uso": ev["porcentaje_uso"],
                              "nivel": ev["nivel_alerta"]})
        if comps:
            comps.sort(key=lambda c: c["km_restantes"])
            critico = comps[0]
            nivel = "VENCIDO" if critico["nivel"] == "VENCIDO" else "PROXIMO"
            out.append({"vehiculo_id": v.id, "placa": v.placa, "tipo_vehiculo": v.tipo.value, "marca": v.marca,
                        "modelo": v.modelo, "anio": v.anio, "estado": v.estado.value,
                        "odometro_actual": v.odometro_actual, "nivel": nivel,
                        "km_umbral": v.odometro_actual + critico["km_restantes"],
                        "km_diferencia": -critico["km_restantes"],
                        "servicio_recomendado": SERVICIO_POR_TIPO.get(critico["tipo"], "Revisión general"),
                        "ultimo_servicio": ultimos.get(v.id), "componentes": comps})
    return sorted(out, key=lambda a: (a["nivel"] != "VENCIDO", -a["km_diferencia"]))


def costo_por_unidad(ctx, vehiculo_id: int | None, desde: date | None, hasta: date | None) -> list[dict]:
    """UC-21: costo acumulado (repuestos + mano de obra) por unidad, desglosado preventivo/correctivo."""
    total = OrdenTrabajo.costo_repuestos + OrdenTrabajo.costo_mano_obra
    stmt = (select(Vehiculo.id, Vehiculo.placa, Vehiculo.tipo, func.count(OrdenTrabajo.id),
                   func.coalesce(func.sum(OrdenTrabajo.costo_repuestos), 0),
                   func.coalesce(func.sum(OrdenTrabajo.costo_mano_obra), 0),
                   func.coalesce(func.sum(total).filter(OrdenTrabajo.tipo == TipoMantenimiento.PREVENTIVO), 0),
                   func.coalesce(func.sum(total).filter(OrdenTrabajo.tipo == TipoMantenimiento.CORRECTIVO), 0))
            .join(OrdenTrabajo, OrdenTrabajo.vehiculo_id == Vehiculo.id)
            .where(OrdenTrabajo.estado == EstadoOrdenTrabajo.CERRADA)
            .group_by(Vehiculo.id, Vehiculo.placa, Vehiculo.tipo).order_by(Vehiculo.placa))
    if vehiculo_id:
        stmt = stmt.where(Vehiculo.id == vehiculo_id)
    if desde:
        stmt = stmt.where(OrdenTrabajo.fecha_salida >= desde)
    if hasta:
        stmt = stmt.where(OrdenTrabajo.fecha_salida <= hasta)
    return [{"vehiculo_id": r[0], "placa": r[1], "tipo_vehiculo": r[2].value, "cantidad_ordenes": r[3],
             "costo_repuestos": Decimal(r[4]), "costo_mano_obra": Decimal(r[5]),
             "costo_preventivo": Decimal(r[6]), "costo_correctivo": Decimal(r[7]),
             "costo_total": Decimal(r[4]) + Decimal(r[5])} for r in ctx.db.execute(stmt)]


def costo_por_proveedor(ctx, desde: date | None, hasta: date | None) -> list[dict]:
    """RU-CON-10: egresos por taller/proveedor."""
    total = OrdenTrabajo.costo_repuestos + OrdenTrabajo.costo_mano_obra
    stmt = (select(OrdenTrabajo.taller_proveedor, func.count(OrdenTrabajo.id), func.coalesce(func.sum(total), 0))
            .where(OrdenTrabajo.estado == EstadoOrdenTrabajo.CERRADA)
            .group_by(OrdenTrabajo.taller_proveedor).order_by(func.sum(total).desc()))
    if desde:
        stmt = stmt.where(OrdenTrabajo.fecha_salida >= desde)
    if hasta:
        stmt = stmt.where(OrdenTrabajo.fecha_salida <= hasta)
    return [{"taller_proveedor": r[0], "cantidad_ordenes": r[1], "costo_total": Decimal(r[2])}
            for r in ctx.db.execute(stmt)]
