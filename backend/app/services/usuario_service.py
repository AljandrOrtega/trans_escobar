"""UC-02 Gestionar usuarios, roles y permisos."""
from sqlalchemy import func, or_, select

from app.core.deps import invalidar_usuario
from app.core.exceptions import BusinessRuleError, ConflictError, ForbiddenError
from app.core.security import hash_password
from app.models import Usuario
from app.models.enums import AccionAuditoria, Rol
from app.repositories.base import get_or_404, ilike, paginate
from app.schemas.usuario import UsuarioCreate, UsuarioUpdate
from app.services.auditoria_service import auditar, snapshot

MOD = "usuarios"


def listar(ctx, *, q: str | None, rol: Rol | None, activo: bool | None, page: int, page_size: int) -> dict:
    stmt = select(Usuario).order_by(Usuario.id)  # orden de registro, como en el diseño
    if q:
        stmt = stmt.where(or_(Usuario.nombre_completo.ilike(ilike(q)), Usuario.username.ilike(ilike(q)),
                              Usuario.email.ilike(ilike(q))))
    if rol:
        stmt = stmt.where(Usuario.rol == rol)
    if activo is not None:
        stmt = stmt.where(Usuario.activo == activo)
    return paginate(ctx.db, stmt, page, page_size)


def _validar_unicos(ctx, username: str | None, email: str | None, excluir_id: int | None = None) -> None:
    conds = []
    if username:
        conds.append(func.lower(Usuario.username) == username.lower())
    if email:
        conds.append(func.lower(Usuario.email) == email.lower())
    if not conds:
        return
    stmt = select(Usuario.id).where(or_(*conds))
    if excluir_id:
        stmt = stmt.where(Usuario.id != excluir_id)
    if ctx.db.execute(stmt).first():
        raise ConflictError("El usuario o correo ya se encuentra registrado", code="USUARIO_DUPLICADO")


def _solo_gerente_toca_gerentes(ctx, rol: Rol) -> None:
    if rol == Rol.GERENTE and ctx.usuario.rol != Rol.GERENTE:
        raise ForbiddenError("Solo un Gerente puede crear o modificar cuentas de Gerente")


def crear(ctx, data: UsuarioCreate) -> Usuario:
    _solo_gerente_toca_gerentes(ctx, data.rol)
    _validar_unicos(ctx, data.username, data.email)
    u = Usuario(nombre_completo=data.nombre_completo.strip(), username=data.username.strip().lower(),
                email=data.email.lower() if data.email else None, telefono=data.telefono,
                password_hash=hash_password(data.password),
                rol=data.rol, activo=True)
    ctx.db.add(u)
    ctx.db.flush()
    auditar(ctx, MOD, AccionAuditoria.CREAR, entidad="usuario", entidad_id=u.id, despues=snapshot(u),
            descripcion=f"Usuario {u.username} ({u.rol.value})")
    return u


def actualizar(ctx, user_id: int, data: UsuarioUpdate) -> Usuario:
    u = get_or_404(ctx.db, Usuario, user_id, "Usuario")
    _solo_gerente_toca_gerentes(ctx, u.rol)
    if data.rol:
        _solo_gerente_toca_gerentes(ctx, data.rol)
    if u.id == ctx.usuario.id and (data.activo is False or (data.rol and data.rol != u.rol)):
        raise BusinessRuleError("No puede desactivar ni cambiar el rol de su propia cuenta")
    _validar_unicos(ctx, None, data.email, excluir_id=u.id)
    antes = snapshot(u)
    for campo, valor in data.model_dump(exclude_unset=True).items():
        setattr(u, campo, valor.lower() if campo == "email" and valor else valor)
    invalidar_usuario(u.id)  # p. ej. al desactivarlo, deja de tener acceso de inmediato
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="usuario", entidad_id=u.id, antes=antes,
            despues=snapshot(u))
    return u


def resetear_password(ctx, user_id: int, nueva: str) -> None:
    u = get_or_404(ctx.db, Usuario, user_id, "Usuario")
    _solo_gerente_toca_gerentes(ctx, u.rol)
    u.password_hash = hash_password(nueva)
    invalidar_usuario(u.id)
    auditar(ctx, MOD, AccionAuditoria.MODIFICAR, entidad="usuario", entidad_id=u.id,
            descripcion=f"Restablecimiento de contraseña de {u.username}")
