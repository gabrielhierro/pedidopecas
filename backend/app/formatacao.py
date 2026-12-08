from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

CENTAVOS = Decimal("0.01")


def como_decimal(valor: object) -> Decimal:
    if isinstance(valor, Decimal):
        return valor
    if isinstance(valor, float):
        return Decimal(str(round(valor, 2)))
    return Decimal(str(valor))


def decimal_dinheiro(valor: object) -> Decimal:
    return como_decimal(valor).quantize(CENTAVOS, rounding=ROUND_HALF_UP)


def texto_dinheiro(valor: object) -> str:
    return f"{decimal_dinheiro(valor):.2f}"


def texto_data_hora(valor: datetime) -> str:
    if valor.tzinfo is None:
        valor = valor.replace(tzinfo=UTC)
    return valor.astimezone(UTC).isoformat(timespec="seconds")


def texto_data(valor: datetime) -> str:
    if valor.tzinfo is None:
        valor = valor.replace(tzinfo=UTC)
    return valor.astimezone(UTC).strftime("%Y-%m-%d")
