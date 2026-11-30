"""UC-06 Programar viajes, UC-07 Boleta de descarga, UC-10/11 Planilla y filtros, UC-17 Odómetro."""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.formato import bs
from app.core.exceptions import BusinessRuleError, ForbiddenError, NotFoundError
from app.core.permissions import P_FECHA_SIN_LIMITE, P_ODOMETRO, P_PORTAL_CHOFER
from app.core.timeutils import ahora, hoy
from app.models import (
    BoletaDescarga,
    Cliente,
    Conductor,
    Factura,
    FondoViaje,
    IncidenciaViaje,
    Liquidacion,
    Producto,
    Ruta,
    Vehiculo,
    Viaje,
)
from app.models.enums import (
    TIPOS_MOTORIZADOS,
    VIAJE_ACTIVO,
    AccionAuditoria,
    EstadoConductor,
    EstadoFactura,
    EstadoVehiculo,
    EstadoViaje,
    TipoLectura,
    TipoVehiculo,
)
from app.repositories.base import get_or_404, ilike, paginate
from app.schemas.viaje import BoletaIn, FondoIn, IncidenciaIn, ViajeCreate, ViajeUpdate
from app.services import odometro_service, parametro_service, periodo_service
from app.services.auditoria_service import auditar, snapshot
from app.services.flota_service import estado_tras_liberar, requiere_mantenimiento

MOD = "viajes"


def _cargar():
    return (joinedload(Viaje.cliente), joinedload(Viaje.producto), joinedload(Viaje.ruta),
            joinedload(Viaje.tractocamion), joinedload(Viaje.semirremolque), joinedload(Viaje.conductor),
            selectinload(Viaje.fondos), joinedload(Viaje.boleta))


def obtener(db: Session, viaje_id: int, *, for_update: bool = False) -> Viaje:
    stmt = select(Viaje).options(*_cargar(), selectinload(Viaje.incidencias)).where(Viaje.id == viaje_id)
    if for_update:
        # Bloquea la fila del viaje en la misma consulta que lo carga (antes eran dos idas y vueltas).
        # "OF viajes": el bloqueo no puede aplicarse a las tablas unidas con LEFT JOIN.
        stmt = stmt.with_for_update(of=Viaje)
    v = db.execute(stmt).unique().scalar_one_or_none()
    if v is None:
        raise NotFoundError("Viaje no encontrado")
    return v


# ---------------- Validaciones de despacho (RN-01, RN-02, RN-04) ----------------
def _bloquear(db: Session, model, id_):
    return db.execute(select(model).where(model.id == id_).with_for_update()).scalar_one_or_none()


MSG_UNA_UNIDAD = "Un viaje usa una sola unidad: tractocamión o semirremolque, no ambos a la vez"


def _validar_unidad(db: Session, vehiculo_id: int, *, semirremolque: bool | None,
                    viaje_actual_id: int | None = None) -> Vehiculo:
    """semirremolque=None: la unidad única del viaje, de cualquier tipo (tractocamión, volqueta o semirremolque)."""
    v = _bloquear(db, Vehiculo, vehiculo_id)  # FOR UPDATE: evita doble asignación simultánea
    if v is None or not v.activo:
        raise BusinessRuleError("La unidad seleccionada no existe o está dada de baja")
    if semirremolque and v.tipo != TipoVehiculo.SEMIRREMOLQUE:
        raise BusinessRuleError(f"La unidad {v.placa} no es un semirremolque")
    if semirremolque is False and v.tipo not in TIPOS_MOTORIZADOS:
        raise BusinessRuleError(f"La unidad {v.placa} no es una unidad motorizada (tractocamión o volqueta)")
    if requiere_mantenimiento(v) or v.estado == EstadoVehiculo.MANTENIMIENTO_PENDIENTE:
        raise BusinessRuleError(f"La unidad {v.placa} cumplió su ciclo de kilometraje y debe pasar por "
                                "mantenimiento preventivo", code="RN-04")
    if v.estado != EstadoVehiculo.DISPONIBLE:
        estados = {EstadoVehiculo.EN_VIAJE: "en viaje", EstadoVehiculo.EN_TALLER: "en taller",
                   EstadoVehiculo.FUERA_DE_SERVICIO: "fuera de servicio"}
        raise BusinessRuleError(f"La unidad {v.placa} no está disponible: se encuentra {estados.get(v.estado, v.estado)}",
                                code="RN-01")
    ocupado = select(Viaje.id).where(or_(Viaje.tractocamion_id == v.id, Viaje.semirremolque_id == v.id),
                                     Viaje.estado.in_(VIAJE_ACTIVO))
    if viaje_actual_id:
        ocupado = ocupado.where(Viaje.id != viaje_actual_id)
    if db.execute(ocupado).first():
        raise BusinessRuleError(f"La unidad {v.placa} ya está asignada a otro viaje activo", code="RN-01")
    return v


def _validar_conductor(db: Session, conductor_id: int, fecha_salida: date, viaje_actual_id: int | None = None) -> Conductor:
    c = _bloquear(db, Conductor, conductor_id)
    if c is None:
        raise BusinessRuleError("El conductor seleccionado no existe")
    if c.estado != EstadoConductor.ACTIVO:
        raise BusinessRuleError(f"El conductor {c.nombre_completo} no está habilitado (estado: {c.estado.value})",
                                code="RN-02")
    if c.licencia_vencimiento < max(hoy(), fecha_salida):
        raise BusinessRuleError(f"La licencia de {c.nombre_completo} está vencida o vence antes de la salida "
                                f"({c.licencia_vencimiento:%d/%m/%Y})", code="RN-02")
    ocupado = select(Viaje.id).where(Viaje.conductor_id == c.id, Viaje.estado.in_(VIAJE_ACTIVO))
    if viaje_actual_id:
        ocupado = ocupado.where(Viaje.id != viaje_actual_id)
    if db.execute(ocupado).first():
        raise BusinessRuleError(f"El conductor {c.nombre_completo} ya tiene otro viaje activo", code="RN-02")
    return c


def _validar_activo(db: Session, model, id_, nombre: str):
    obj = get_or_404(db, model, id_, nombre)
    if not getattr(obj, "activo", True):
        raise BusinessRuleError(f"{nombre} está inactivo")
    return obj


def _liberar(db: Session, ctx, v: Vehiculo | None) -> None:
    if v is not None and v.estado == EstadoVehiculo.EN_VIAJE:
        v.estado = estado_tras_liberar(db, v)


# ---------------- Programación (UC-06) ----------------
def _validar_fecha_salida(ctx, fecha: date) -> None:
    """La salida programada no puede ser muy antigua (mismo plazo que los documentos, salvo Gerencia) ni
    estar a más de un año: evita órdenes con fechas mal tipeadas (p. ej. 2025 en lugar de 2026)."""
    if fecha > hoy() + timedelta(days=365):
        raise BusinessRuleError("La fecha de salida no puede estar a más de un año en el futuro")
    limite = parametro_service.obtener_int(ctx.db, "DIAS_MAX_ANTIGUEDAD_REGISTRO")
    if not ctx.puede(P_FECHA_SIN_LIMITE) and fecha < hoy() - timedelta(days=limite):
        raise BusinessRuleError(f"La fecha de salida no puede ser anterior a {limite} días; "
                                "un despacho más antiguo requiere autorización de Gerencia")


def crear(ctx, data: ViajeCreate) -> Viaje:
    db = ctx.db
    _validar_fecha_salida(ctx, data.fecha_salida_programada)
    _validar_activo(db, Cliente, data.cliente_id, "El cliente")
    _validar_activo(db, Producto, data.producto_id, "El producto")
    if data.ruta_id:
        _validar_activo(db, Ruta, data.ruta_id, "La ruta")
    else:
        from app.services.comercial_service import ruta_por_texto
        data.ruta_id = ruta_por_texto(ctx, data.origen, data.destino).id
    # Una sola unidad por viaje (tractocamión, volqueta o semirremolque); se guarda en tractocamion_id
    if data.semirremolque_id:
        raise BusinessRuleError(MSG_UNA_UNIDAD, code="UNA_UNIDAD")
    tracto = _validar_unidad(db, data.tractocamion_id, semirremolque=None)
    _validar_conductor(db, data.conductor_id, data.fecha_salida_programada)

    v = Viaje(**data.model_dump(exclude={"fondos", "origen", "destino"}), estado=EstadoViaje.PROGRAMADO, creado_por_id=ctx.usuario.id)
    for f in data.fondos:
        v.fondos.append(FondoViaje(concepto=f.concepto, monto=f.monto, forma_entrega=f.forma_entrega,
                                   fecha=f.fecha or hoy(), registrado_por_id=ctx.usuario.id))
    db.add(v)
    db.flush()
    v.codigo = f"OD-{data.fecha_salida_programada:%y%m%d}-{v.id:03d}"  # orden de despacho (diseño UC-06)
    tracto.estado = EstadoVehiculo.EN_VIAJE
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="viaje", entidad_id=v.id, despues=snapshot(v),
            descripcion=f"Despacho {v.codigo}: {tracto.placa}, fondos {bs(v.total_fondos)}")
    return obtener(db, v.id)


def actualizar(ctx, viaje_id: int, data: ViajeUpdate) -> Viaje:
    """UC-06 alt. A: reasignación antes de iniciar el tramo."""
    db = ctx.db
    v = obtener(db, viaje_id, for_update=True)
    if v.estado != EstadoViaje.PROGRAMADO:
        raise BusinessRuleError("Solo se pueden modificar viajes que aún no iniciaron ruta")
    antes = snapshot(v)
    cambios = data.model_dump(exclude_unset=True)
    fecha = cambios.get("fecha_salida_programada") or v.fecha_salida_programada
    if "fecha_salida_programada" in cambios:
        _validar_fecha_salida(ctx, fecha)

    if data.semirremolque_id:
        raise BusinessRuleError(MSG_UNA_UNIDAD, code="UNA_UNIDAD")
    if data.tractocamion_id and data.tractocamion_id != v.tractocamion_id:
        nuevo = _validar_unidad(db, data.tractocamion_id, semirremolque=None, viaje_actual_id=v.id)
        _liberar(db, ctx, v.tractocamion)
        nuevo.estado = EstadoVehiculo.EN_VIAJE
        v.tractocamion = nuevo
    # Viajes antiguos que llevaban dos unidades: la reasignación deja solo la principal
    if v.semirremolque and (data.quitar_semirremolque or data.tractocamion_id):
        _liberar(db, ctx, v.semirremolque)
        v.semirremolque = None
    if (data.conductor_id and data.conductor_id != v.conductor_id) or "fecha_salida_programada" in cambios:
        v.conductor = _validar_conductor(db, data.conductor_id or v.conductor_id, fecha, viaje_actual_id=v.id)

    for k in ("fecha_salida_programada", "fecha_llegada_estimada", "toneladas_programadas", "observaciones"):
        if k in cambios:
            setattr(v, k, cambios[k])
    if v.fecha_llegada_estimada and v.fecha_llegada_estimada < v.fecha_salida_programada:
        raise BusinessRuleError("La fecha de llegada estimada no puede ser anterior a la salida")
    db.flush()
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="viaje", entidad_id=v.id, antes=antes, despues=snapshot(v),
            descripcion=f"Reasignación/edición de {v.codigo}")
    return obtener(db, v.id)


def anular(ctx, viaje_id: int, motivo: str) -> Viaje:
    v = obtener(ctx.db, viaje_id, for_update=True)
    if v.estado != EstadoViaje.PROGRAMADO:
        raise BusinessRuleError("Solo se pueden anular viajes que aún no iniciaron ruta")
    v.estado = EstadoViaje.ANULADO
    _liberar(ctx.db, ctx, v.tractocamion)
    _liberar(ctx.db, ctx, v.semirremolque)
    auditar(ctx, MOD, AccionAuditoria.ANULAR, entidad="viaje", entidad_id=v.id, descripcion=f"{v.codigo}: {motivo}")
    return v


def agregar_fondo(ctx, viaje_id: int, data: FondoIn) -> FondoViaje:
    v = obtener(ctx.db, viaje_id)
    if v.estado not in VIAJE_ACTIVO:
        raise BusinessRuleError("Solo se pueden entregar fondos a viajes activos")
    f = FondoViaje(viaje_id=v.id, concepto=data.concepto, monto=data.monto, forma_entrega=data.forma_entrega,
                   fecha=data.fecha or hoy(), registrado_por_id=ctx.usuario.id)
    ctx.db.add(f)
    ctx.db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="fondo_viaje", entidad_id=f.id, despues=snapshot(f),
            descripcion=f"Fondo adicional {data.concepto.value} para {v.codigo}")
    return f


# ---------------- Ejecución en ruta (UC-17, RU-CHO-03, RU-ADM-10) ----------------
def verificar_acceso_chofer(ctx, v: Viaje) -> None:
    """El chofer solo opera sus propios viajes; el administrador puede registrar en su nombre."""
    if ctx.puede(P_ODOMETRO):
        return
    if ctx.puede(P_PORTAL_CHOFER) and v.conductor.usuario_id == ctx.usuario.id:
        return
    raise ForbiddenError("Este viaje no está asignado a su cuenta")


def registrar_lectura(ctx, viaje_id: int, tipo: TipoLectura, lectura: int) -> dict:
    db = ctx.db
    v = obtener(db, viaje_id, for_update=True)
    verificar_acceso_chofer(ctx, v)
    tracto = v.tractocamion
    alerta = False
    if tipo == TipoLectura.INICIO:
        if v.estado != EstadoViaje.PROGRAMADO:
            raise BusinessRuleError("La lectura de inicio solo se registra en viajes programados")
        alerta = odometro_service.registrar_lectura(ctx, tracto, lectura, tipo, v)
        v.odometro_inicial = lectura
        v.fecha_salida_real = ahora()
        v.estado = EstadoViaje.EN_TRANSITO
    elif tipo == TipoLectura.FIN:
        if v.estado not in (EstadoViaje.EN_TRANSITO, EstadoViaje.CARGA_ENTREGADA):
            raise BusinessRuleError("La lectura final solo se registra en viajes en tránsito")
        if v.odometro_final is not None:
            raise BusinessRuleError("El viaje ya tiene registrada la lectura final")
        if lectura < (v.odometro_inicial or 0):
            raise BusinessRuleError(odometro_service.MSG_INFERIOR, code="ODOMETRO_INVALIDO")
        alerta = odometro_service.registrar_lectura(ctx, tracto, lectura, tipo, v)
        v.odometro_final = lectura
        if v.estado == EstadoViaje.EN_TRANSITO:  # "02 Fin de tramo": llegó al destino
            v.estado = EstadoViaje.CARGA_ENTREGADA
            v.fecha_entrega = ahora()
    elif tipo == TipoLectura.CONTROL:
        if v.estado not in VIAJE_ACTIVO:
            raise BusinessRuleError("El viaje no está activo")
        alerta = odometro_service.registrar_lectura(ctx, tracto, lectura, tipo, v)
    else:
        raise BusinessRuleError("Tipo de lectura no válido para un viaje")
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="lectura_odometro", entidad_id=v.id,
            descripcion=f"{v.codigo}: lectura {tipo.value} {lectura} km")
    return {"viaje": obtener(db, v.id), "alerta_mantenimiento": alerta}


def marcar_entrega(ctx, viaje_id: int) -> Viaje:
    v = obtener(ctx.db, viaje_id, for_update=True)
    verificar_acceso_chofer(ctx, v)
    if v.estado != EstadoViaje.EN_TRANSITO:
        raise BusinessRuleError("Solo un viaje en tránsito puede marcarse como 'Carga entregada'")
    v.estado = EstadoViaje.CARGA_ENTREGADA
    v.fecha_entrega = ahora()
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="viaje", entidad_id=v.id,
            descripcion=f"{v.codigo}: carga entregada")
    return v


def registrar_incidencia(ctx, viaje_id: int, data: IncidenciaIn) -> IncidenciaViaje:
    v = obtener(ctx.db, viaje_id)
    verificar_acceso_chofer(ctx, v)
    if v.estado not in VIAJE_ACTIVO:
        raise BusinessRuleError("Solo se registran incidencias en viajes activos")
    inc = IncidenciaViaje(viaje_id=v.id, tipo=data.tipo, descripcion=data.descripcion,
                          registrado_por_id=ctx.usuario.id)
    ctx.db.add(inc)
    ctx.db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="incidencia", entidad_id=inc.id,
            descripcion=f"{v.codigo}: {data.tipo}")
    return inc


# ---------------- Boleta final de descarga (UC-07) ----------------
def registrar_boleta(ctx, viaje_id: int, data: BoletaIn) -> Viaje:
    db = ctx.db
    v = obtener(db, viaje_id, for_update=True)
    if v.estado not in (EstadoViaje.EN_TRANSITO, EstadoViaje.CARGA_ENTREGADA):
        raise BusinessRuleError("El viaje debe estar 'En tránsito' o 'Carga entregada' para registrar la boleta")
    if v.boleta is not None:
        raise BusinessRuleError("El viaje ya tiene una boleta de descarga registrada")

    periodo_service.validar_fecha(ctx, data.fecha_emision)  # include UC-08

    # include UC-09: el cierre exige el kilometraje final
    tracto = v.tractocamion
    if v.odometro_inicial is None:
        if data.odometro_inicial is None:
            raise BusinessRuleError("Falta la lectura inicial del odómetro del viaje", code="ODOMETRO_REQUERIDO")
        odometro_service.registrar_lectura(ctx, tracto, data.odometro_inicial, TipoLectura.INICIO, v)
        v.odometro_inicial = data.odometro_inicial
    if v.odometro_final is None:
        if data.odometro_final is None:
            raise BusinessRuleError("Debe registrar el kilometraje final del odómetro para cerrar el viaje",
                                    code="ODOMETRO_REQUERIDO")
        if data.odometro_final < v.odometro_inicial:
            raise BusinessRuleError(odometro_service.MSG_INFERIOR, code="ODOMETRO_INVALIDO")
        odometro_service.registrar_lectura(ctx, tracto, data.odometro_final, TipoLectura.FIN, v)
        v.odometro_final = data.odometro_final
    elif data.odometro_final is not None and data.odometro_final != v.odometro_final:
        raise BusinessRuleError(f"El chofer ya reportó {v.odometro_final} km como lectura final; corrija el dato")
    if v.semirremolque:
        odometro_service.sumar_recorrido(ctx, v.semirremolque, v.distancia_km or 0, v)

    boleta = BoletaDescarga(
        viaje_id=v.id, numero_boleta=data.numero_boleta.strip(), fecha_emision=data.fecha_emision,
        peso_bruto_kg=data.peso_bruto_kg, tara_kg=data.tara_kg, peso_neto_kg=data.peso_bruto_kg - data.tara_kg,
        peso_neto_origen_kg=data.peso_neto_origen_kg, lugar_balanza=data.lugar_balanza,
        observaciones=data.observaciones, registrado_por_id=ctx.usuario.id)
    db.add(boleta)
    v.estado = EstadoViaje.COMPLETADO
    v.fecha_cierre = ahora()
    if v.fecha_entrega is None:
        v.fecha_entrega = v.fecha_cierre
    _liberar(db, ctx, tracto)
    _liberar(db, ctx, v.semirremolque)
    db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="boleta_descarga", entidad_id=boleta.id, despues=snapshot(boleta),
            descripcion=f"Boleta {boleta.numero_boleta} de {v.codigo}: {boleta.peso_neto_kg} kg netos")
    v.boleta = boleta  # el viaje ya cargado queda con su boleta, sin volver a consultarlo
    if data.descuento_merma is not None:  # "Guardar Boleta y Pasar a Liquidación"
        from app.schemas.finanzas import LiquidacionIn
        from app.services import liquidacion_service
        try:
            with db.begin_nested():
                liquidacion_service.crear(ctx, v.id, LiquidacionIn(fecha_liquidacion=data.fecha_emision,
                                                                   descuento_merma=data.descuento_merma), viaje=v)
        except (BusinessRuleError, NotFoundError):
            pass  # p. ej. sin tarifa vigente: la boleta queda registrada y la liquidación se hace en UC-26
    return v


# ---------------- Consultas (UC-10, UC-11, RU-ADM-08, RU-ADM-11) ----------------
def listar(ctx, f: dict, page: int, page_size: int) -> dict:
    stmt = select(Viaje).options(*_cargar())
    conds = []
    if f.get("q"):
        conds.append(Viaje.codigo.ilike(ilike(f["q"])))
    if f.get("buscar"):  # buscador libre: código, placa o chofer
        t = ilike(f["buscar"])
        conds.append(or_(Viaje.codigo.ilike(t), Viaje.tractocamion.has(Vehiculo.placa.ilike(t)),
                         Viaje.semirremolque.has(Vehiculo.placa.ilike(t)),
                         Viaje.conductor.has(Conductor.nombre_completo.ilike(t))))
    if f.get("estados"):
        conds.append(Viaje.estado.in_(f["estados"]))
    for campo in ("cliente_id", "conductor_id", "producto_id", "ruta_id"):
        if f.get(campo):
            conds.append(getattr(Viaje, campo) == f[campo])
    if f.get("vehiculo_id"):
        conds.append(or_(Viaje.tractocamion_id == f["vehiculo_id"], Viaje.semirremolque_id == f["vehiculo_id"]))
    if f.get("placa"):
        conds.append(Viaje.tractocamion.has(Vehiculo.placa.ilike(ilike(f["placa"]))) |
                     Viaje.semirremolque.has(Vehiculo.placa.ilike(ilike(f["placa"]))))
    if f.get("conductor"):
        t = ilike(f["conductor"])
        conds.append(Viaje.conductor.has(or_(Conductor.nombre_completo.ilike(t), Conductor.ci.ilike(t))))
    if f.get("cliente"):
        conds.append(Viaje.cliente.has(Cliente.razon_social.ilike(ilike(f["cliente"]))))
    if f.get("producto"):
        conds.append(Viaje.producto.has(Producto.nombre.ilike(ilike(f["producto"]))))
    if f.get("origen"):
        conds.append(Viaje.ruta.has(Ruta.origen.ilike(ilike(f["origen"]))))
    if f.get("destino"):
        conds.append(Viaje.ruta.has(Ruta.destino.ilike(ilike(f["destino"]))))
    if f.get("fecha_desde"):
        conds.append(Viaje.fecha_salida_programada >= f["fecha_desde"])
    if f.get("fecha_hasta"):
        conds.append(Viaje.fecha_salida_programada <= f["fecha_hasta"])
    if f.get("sin_factura"):
        conds.append(~exists().where(Factura.viaje_id == Viaje.id, Factura.estado != EstadoFactura.ANULADA))
    if conds:
        stmt = stmt.where(and_(*conds))
    stmt = stmt.order_by(Viaje.fecha_salida_programada.desc(), Viaje.id.desc())
    res = paginate(ctx.db, stmt, page, page_size)
    ids = select(Viaje.id).where(and_(*conds)) if conds else select(Viaje.id)
    kg = ctx.db.execute(select(func.coalesce(func.sum(BoletaDescarga.peso_neto_kg), 0))
                        .where(BoletaDescarga.viaje_id.in_(ids))).scalar_one()
    res["toneladas_total"] = (Decimal(kg) / 1000).quantize(Decimal("0.01"))
    return res


def detalle(db: Session, v: Viaje) -> dict:
    from app.schemas.viaje import ViajeDetalleOut
    data = ViajeDetalleOut.model_validate(v).model_dump()
    data["odometro_actual_tracto"] = v.tractocamion.odometro_actual if v.tractocamion else None
    data["liquidacion_id"] = db.execute(select(Liquidacion.id).where(Liquidacion.viaje_id == v.id)).scalar_one_or_none()
    return data


def en_curso(ctx) -> dict[str, list[Viaje]]:
    """RU-ADM-08: viajes activos agrupados por estado de ruta."""
    rows = ctx.db.execute(select(Viaje).options(*_cargar()).where(Viaje.estado.in_(VIAJE_ACTIVO))
                          .order_by(Viaje.fecha_llegada_estimada.nulls_last(), Viaje.id)).unique().scalars().all()
    grupos: dict[str, list[Viaje]] = {e.value: [] for e in (EstadoViaje.PROGRAMADO, EstadoViaje.EN_TRANSITO,
                                                             EstadoViaje.CARGA_ENTREGADA)}
    for v in rows:
        grupos[v.estado.value].append(v)
    return grupos


# ---------------- Portal del chofer (UC-18) ----------------
def conductor_de_usuario(ctx) -> Conductor:
    c = ctx.db.execute(select(Conductor).where(Conductor.usuario_id == ctx.usuario.id)).scalar_one_or_none()
    if c is None:
        raise NotFoundError("Su cuenta no está vinculada a una ficha de conductor; comuníquese con el administrador")
    return c


def viaje_activo_de(ctx, conductor: Conductor) -> Viaje | None:
    return ctx.db.execute(select(Viaje).options(*_cargar(), selectinload(Viaje.incidencias))
                          .where(Viaje.conductor_id == conductor.id, Viaje.estado.in_(VIAJE_ACTIVO))
                          .order_by(Viaje.fecha_salida_programada).limit(1)).unique().scalar_one_or_none()
