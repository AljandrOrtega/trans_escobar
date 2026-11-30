"""Formato de cifras para mensajes al usuario, igual que en la interfaz (formato boliviano)."""
from decimal import ROUND_HALF_UP, Decimal

CENTAVO = Decimal("0.01")


def centavos(valor) -> Decimal:
    """Redondea a 2 decimales (centavos), para comparar montos sin errores de redondeo."""
    return Decimal(str(valor)).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def bs(valor) -> str:
    """1080 → "1.080,00 Bs" (punto de miles y coma decimal, como en la interfaz)."""
    texto = f"{centavos(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{texto} Bs"


def km(valor: int) -> str:
    """185945 → "185.945 km"."""
    return f"{valor:,}".replace(",", ".") + " km"
