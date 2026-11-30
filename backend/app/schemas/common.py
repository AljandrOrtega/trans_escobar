from decimal import Decimal
from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

T = TypeVar("T")

# Los montos viajan al frontend como número JSON (no como string). Los cálculos se hacen con Decimal en el backend.
Money = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float, when_used="json")]
MoneyIn = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class Mensaje(BaseModel):
    detail: str


class Ref(ORMModel):
    """Referencia corta a otra entidad para mostrar en tablas."""
    id: int
    nombre: str
