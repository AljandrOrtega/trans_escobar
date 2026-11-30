"""UC-01 Iniciar sesión y control de acceso por rol."""
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthError, BusinessRuleError, ForbiddenError
from app.core.permissions import permisos_de
from app.core.security import create_access_token, hash_password, verify_password
from app.core.timeutils import ahora
from app.models import Conductor, Usuario
from app.models.enums import AccionAuditoria
from app.services.auditoria_service import registrar


def _conductor_id(db: Session, user: Usuario) -> int | None:
    return db.execute(select(Conductor.id).where(Conductor.usuario_id == user.id)).scalar_one_or_none()


def sesion(db: Session, user: Usuario) -> dict:
    return {"usuario": user, "permisos": sorted(permisos_de(user.rol)), "conductor_id": _conductor_id(db, user)}


def login(db: Session, usuario: str, password: str, ip: str | None) -> dict:
    ident = usuario.strip().lower()
    user = db.execute(select(Usuario).where(
        or_(func.lower(Usuario.username) == ident, func.lower(Usuario.email) == ident))).scalar_one_or_none()

    if user is None or not verify_password(password, user.password_hash):
        # E1: credenciales inválidas. Se guarda el intento aunque la petición falle.
        registrar(db, user, "seguridad", AccionAuditoria.LOGIN_FALLIDO, username=usuario[:50], ip=ip,
                  descripcion="Usuario o contraseña incorrectos")
        db.commit()
        raise AuthError("Usuario o contraseña incorrectos", code="CREDENCIALES_INVALIDAS")

    if not user.activo:
        # E2: cuenta desactivada
        registrar(db, user, "seguridad", AccionAuditoria.LOGIN_FALLIDO, ip=ip, descripcion="Cuenta desactivada")
        db.commit()
        raise ForbiddenError("Su cuenta está desactivada. Comuníquese con el administrador.", code="CUENTA_INACTIVA")

    user.ultimo_acceso = ahora()
    registrar(db, user, "seguridad", AccionAuditoria.LOGIN, ip=ip, descripcion="Inicio de sesión")
    token, expires_in = create_access_token(user.id, user.rol.value)
    return {"access_token": token, "expires_in": expires_in, **sesion(db, user)}


def cambiar_password(ctx, actual: str, nueva: str) -> None:
    if not verify_password(actual, ctx.usuario.password_hash):
        raise BusinessRuleError("La contraseña actual no es correcta")
    ctx.usuario.password_hash = hash_password(nueva)
    registrar(ctx.db, ctx.usuario, "seguridad", AccionAuditoria.MODIFICAR, entidad="usuario",
              entidad_id=ctx.usuario.id, descripcion="Cambio de contraseña", ip=ctx.ip)
