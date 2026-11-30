"""Errores de dominio. Todos se devuelven al frontend como JSON:
{"detail": "mensaje en español", "code": "CODIGO"}
"""
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, IntegrityError


class AppError(Exception):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "ERROR"

    def __init__(self, detail: str, code: str | None = None):
        super().__init__(detail)
        self.detail = detail
        if code:
            self.code = code


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "NO_ENCONTRADO"


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    code = "CONFLICTO"


class BusinessRuleError(AppError):
    """Violación de una regla de negocio (RN-01..RN-05) o de un flujo de excepción."""
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    code = "REGLA_NEGOCIO"


class AuthError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "NO_AUTENTICADO"


class ForbiddenError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "SIN_PERMISO"


_MENSAJES_VALIDACION = {
    "missing": "Campo obligatorio",
    "string_too_short": "Texto demasiado corto",
    "string_too_long": "Texto demasiado largo",
    "greater_than": "Debe ser mayor a {gt}",
    "greater_than_equal": "Debe ser mayor o igual a {ge}",
    "less_than_equal": "Debe ser menor o igual a {le}",
    "decimal_parsing": "Debe ser un número válido",
    "int_parsing": "Debe ser un número entero",
    "float_parsing": "Debe ser un número válido",
    "date_from_datetime_parsing": "Fecha inválida",
    "date_parsing": "Fecha inválida",
    "enum": "Valor no permitido",
    "string_pattern_mismatch": "Formato inválido",
    "less_than": "Debe ser menor a {lt}",
    "decimal_max_places": "Use como máximo {decimal_places} decimales",
    "decimal_max_digits": "El número es demasiado grande",
    "decimal_whole_digits": "El número es demasiado grande",
    "int_from_float": "Debe ser un número entero",
    "bool_parsing": "Debe ser sí o no",
    "string_type": "Debe ser un texto",
    "int_type": "Debe ser un número entero",
    "list_type": "Debe ser una lista",
    "json_invalid": "Datos con formato inválido",
    "date_type": "Fecha inválida",
    "datetime_parsing": "Fecha y hora inválidas",
    "literal_error": "Valor no permitido",
}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail, "code": exc.code})

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError):
        errores = []
        for e in exc.errors():
            campo = ".".join(str(p) for p in e.get("loc", []) if p not in ("body", "query", "path"))
            plantilla = _MENSAJES_VALIDACION.get(e.get("type", ""))
            try:
                msg = plantilla.format(**e.get("ctx", {})) if plantilla else e.get("msg")
            except (KeyError, IndexError):
                msg = e.get("msg")
            # Los validadores propios ya traen el texto en español: se quita el prefijo técnico de Pydantic
            msg = str(msg).removeprefix("Value error, ").removeprefix("Assertion failed, ")
            errores.append({"campo": campo, "mensaje": msg})
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": "Datos inválidos, revise los campos marcados.", "code": "VALIDACION", "errors": errores},
        )

    @app.exception_handler(DataError)
    async def _data_error(_: Request, exc: DataError):
        # p. ej. un texto más largo que la columna: antes se perdía en silencio tras responder 200
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": "Algún dato excede el tamaño o formato permitido; revise los campos e intente de nuevo.",
                     "code": "DATO_INVALIDO"},
        )

    @app.exception_handler(IntegrityError)
    async def _integrity_error(_: Request, exc: IntegrityError):
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": "El registro entra en conflicto con datos existentes (valor duplicado o referencia inválida).",
                     "code": "INTEGRIDAD"},
        )
