"""UC-09 Actualizar odómetro y kilometraje de la unidad (invocado por UC-07, UC-17 y UC-20)."""
from app.core.exceptions import BusinessRuleError
from app.core.formato import km
from app.models import LecturaOdometro, Vehiculo, Viaje
from app.models.enums import EstadoVehiculo, TipoLectura
from app.services import parametro_service
from app.services.flota_service import requiere_mantenimiento

MSG_INFERIOR = "La lectura del odómetro no puede ser inferior al registro anterior"


def registrar_lectura(ctx, vehiculo: Vehiculo, lectura: int, tipo: TipoLectura, viaje: Viaje | None = None) -> bool:
    """Valida y registra una lectura. Devuelve True si la unidad alcanzó un umbral de mantenimiento (RN-04)."""
    if lectura < vehiculo.odometro_actual:
        raise BusinessRuleError(f"{MSG_INFERIOR} ({km(vehiculo.odometro_actual)})", code="ODOMETRO_INVALIDO")
    # Tope de plausibilidad: un error de tipeo (p. ej. un dígito de más) no se podría corregir después, porque las
    # lecturas nunca pueden bajar. Se aplica a las lecturas de un viaje (un tramo no recorre más que eso); las de
    # taller pueden acumular muchos km sin registrar. El máximo es un parámetro del sistema.
    maximo = parametro_service.obtener_int(ctx.db, "MAX_KM_POR_LECTURA")
    if viaje is not None and maximo and lectura - vehiculo.odometro_actual > maximo:
        raise BusinessRuleError(
            f"La lectura ({km(lectura)}) supera en {km(lectura - vehiculo.odometro_actual)} a la anterior "
            f"({km(vehiculo.odometro_actual)}); el máximo por lectura es {km(maximo)}. Verifique el valor ingresado.",
            code="ODOMETRO_INVALIDO")
    vehiculo.odometro_actual = lectura
    ctx.db.add(LecturaOdometro(vehiculo_id=vehiculo.id, viaje_id=viaje.id if viaje else None, tipo=tipo,
                               lectura=lectura, registrado_por_id=ctx.usuario.id))
    return _evaluar_rn04(vehiculo)


def sumar_recorrido(ctx, vehiculo: Vehiculo, km: int, viaje: Viaje | None = None) -> bool:
    """Para semirremolques (sin odómetro propio): acumula los km del viaje."""
    if km < 0:
        raise BusinessRuleError(MSG_INFERIOR, code="ODOMETRO_INVALIDO")
    return registrar_lectura(ctx, vehiculo, vehiculo.odometro_actual + km, TipoLectura.FIN, viaje)


def _evaluar_rn04(v: Vehiculo) -> bool:
    alcanzo = requiere_mantenimiento(v)
    # Si está en viaje, el cambio de estado se aplica al liberarse (cierre del viaje)
    if alcanzo and v.estado == EstadoVehiculo.DISPONIBLE:
        v.estado = EstadoVehiculo.MANTENIMIENTO_PENDIENTE
    return alcanzo
