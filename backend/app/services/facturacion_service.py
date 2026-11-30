"""UC-27 Registrar facturación y pagos de clientes (cuentas por cobrar)."""
from decimal import Decimal

from sqlalchemy import exists, select
from sqlalchemy.orm import joinedload, selectinload

from app.core.formato import bs, centavos
from app.core.exceptions import BusinessRuleError, ConflictError
from app.models import Factura, Liquidacion, PagoCliente, Viaje
from app.models.enums import (
    AccionAuditoria,
    EstadoFactura,
    EstadoLiquidacion,
    EstadoViaje,
)
from app.repositories.base import get_or_404, paginate
from app.schemas.finanzas import FacturaCreate, PagoIn
from app.services import periodo_service, viaje_service
from app.services.auditoria_service import auditar, snapshot

MOD = "facturacion"
TOLERANCIA = Decimal("0.01")


def pendientes_de_facturar(ctx, cliente_id: int | None, page: int, page_size: int) -> dict:
    """Viajes liquidados sin factura vigente."""
    con_factura = exists().where(Factura.viaje_id == Viaje.id, Factura.estado != EstadoFactura.ANULADA)
    stmt = (select(Viaje).options(*viaje_service._cargar()).where(Viaje.estado == EstadoViaje.LIQUIDADO, ~con_factura)
            .order_by(Viaje.fecha_cierre))
    if cliente_id:
        stmt = stmt.where(Viaje.cliente_id == cliente_id)
    return paginate(ctx.db, stmt, page, page_size)


def crear(ctx, data: FacturaCreate) -> Factura:
    v = viaje_service.obtener(ctx.db, data.viaje_id, for_update=True)
    liq = ctx.db.execute(select(Liquidacion).where(Liquidacion.viaje_id == v.id)).scalar_one_or_none()
    if v.estado != EstadoViaje.LIQUIDADO or liq is None or liq.estado != EstadoLiquidacion.CERRADA:
        raise BusinessRuleError("El viaje debe contar con una Hoja de Liquidación Final cerrada")
    if ctx.db.execute(select(Factura.id).where(Factura.viaje_id == v.id, Factura.estado != EstadoFactura.ANULADA)).first():
        raise ConflictError("El viaje ya tiene una factura vigente")
    if ctx.db.execute(select(Factura.id).where(Factura.numero_factura == data.numero_factura.strip())).first():
        raise ConflictError("El número de factura ya está registrado")
    if data.nit.strip() != v.cliente.nit:
        raise BusinessRuleError(f"El NIT no corresponde al cliente {v.cliente.razon_social} (NIT {v.cliente.nit})")
    if centavos(data.monto) != centavos(liq.total_flete_neto):  # debe coincidir al centavo
        raise BusinessRuleError(f"El monto no coincide con el flete neto de la liquidación ({bs(liq.total_flete_neto)})")
    periodo_service.validar_fecha(ctx, data.fecha_emision)
    f = Factura(numero_factura=data.numero_factura.strip(), cliente_id=v.cliente_id, viaje_id=v.id,
                nit=v.cliente.nit, razon_social=v.cliente.razon_social, fecha_emision=data.fecha_emision,
                concepto=data.concepto or f"Servicio de transporte de {v.producto.nombre}, {v.ruta.nombre} ({v.codigo})",
                monto=data.monto, saldo_pendiente=data.monto, estado=EstadoFactura.PENDIENTE,
                registrado_por_id=ctx.usuario.id)
    ctx.db.add(f)
    ctx.db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="factura", entidad_id=f.id, despues=snapshot(f),
            descripcion=f"Factura {f.numero_factura} por {bs(f.monto)}")
    return obtener(ctx, f.id)


def registrar_pago(ctx, factura_id: int, data: PagoIn) -> Factura:
    f = get_or_404(ctx.db, Factura, factura_id, "Factura", for_update=True)
    if f.estado in (EstadoFactura.ANULADA, EstadoFactura.CANCELADA):
        raise BusinessRuleError(f"La factura está {f.estado.value.lower()}; no admite pagos")
    if centavos(data.monto) > centavos(f.saldo_pendiente):
        raise BusinessRuleError(f"El monto excede el saldo pendiente ({bs(f.saldo_pendiente)})")
    if data.fecha < f.fecha_emision:
        raise BusinessRuleError("La fecha del pago no puede ser anterior a la emisión de la factura")
    periodo_service.validar_fecha(ctx, data.fecha)
    antes = snapshot(f)
    p = PagoCliente(factura_id=f.id, fecha=data.fecha, monto=data.monto, forma_pago=data.forma_pago,
                    referencia=data.referencia, registrado_por_id=ctx.usuario.id)
    ctx.db.add(p)
    f.saldo_pendiente = max(f.saldo_pendiente - data.monto, Decimal("0"))
    if f.saldo_pendiente <= TOLERANCIA:
        f.saldo_pendiente = Decimal("0")
        f.estado = EstadoFactura.CANCELADA
        f.fecha_cancelacion = data.fecha
    else:
        f.estado = EstadoFactura.PARCIAL
    ctx.db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="pago_cliente", entidad_id=p.id, antes=antes,
            despues=snapshot(f), descripcion=f"Pago de {bs(data.monto)} a factura {f.numero_factura}")
    return obtener(ctx, f.id)


def anular(ctx, factura_id: int, motivo: str) -> Factura:
    f = get_or_404(ctx.db, Factura, factura_id, "Factura", for_update=True)
    if f.estado == EstadoFactura.ANULADA:
        raise BusinessRuleError("La factura ya está anulada")
    if f.pagos:
        raise BusinessRuleError("La factura tiene pagos registrados; no puede anularse")
    periodo_service.validar_periodo_abierto(ctx.db, f.fecha_emision)
    f.estado = EstadoFactura.ANULADA
    f.saldo_pendiente = Decimal("0")
    auditar(ctx, MOD, AccionAuditoria.ANULAR, entidad="factura", entidad_id=f.id,
            descripcion=f"Anulación de factura {f.numero_factura}: {motivo}")
    return f


def obtener(ctx, factura_id: int) -> Factura:
    f = ctx.db.execute(select(Factura).options(selectinload(Factura.pagos), joinedload(Factura.viaje))
                       .where(Factura.id == factura_id)).unique().scalar_one_or_none()
    if f is None:
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Factura no encontrada")
    return f


def listar(ctx, *, cliente_id, estado, con_saldo, fecha_desde, fecha_hasta, q, page, page_size) -> dict:
    stmt = select(Factura).options(joinedload(Factura.viaje)).order_by(Factura.fecha_emision.desc(), Factura.id.desc())
    if cliente_id:
        stmt = stmt.where(Factura.cliente_id == cliente_id)
    if estado:
        stmt = stmt.where(Factura.estado == estado)
    if con_saldo:
        stmt = stmt.where(Factura.saldo_pendiente > 0)
    if fecha_desde:
        stmt = stmt.where(Factura.fecha_emision >= fecha_desde)
    if fecha_hasta:
        stmt = stmt.where(Factura.fecha_emision <= fecha_hasta)
    if q:
        stmt = stmt.where(Factura.numero_factura.ilike(f"%{q}%") | Factura.razon_social.ilike(f"%{q}%"))
    return paginate(ctx.db, stmt, page, page_size)
