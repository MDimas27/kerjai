"""Money value object: decimal + explicit currency (INV-02; ARD §6.2).

Never use binary floating point for monetary values.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

CURRENCY_RE = re.compile(r"^[A-Z]{3}$")


class MoneyError(ValueError):
    pass


def to_decimal(value: Decimal | int | str) -> Decimal:
    """Convert to Decimal; floats are rejected (INV-02)."""

    if isinstance(value, float):
        raise MoneyError("binary float is not allowed for monetary values (INV-02)")
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(value)
    except (InvalidOperation, TypeError) as exc:  # pragma: no cover - defensive
        raise MoneyError(f"invalid decimal value: {value!r}") from exc


def validate_currency(currency: str) -> str:
    if not isinstance(currency, str) or not CURRENCY_RE.match(currency):
        raise MoneyError("currency must be an explicit ISO-4217 alpha-3 code")
    return currency


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "amount", to_decimal(self.amount))
        object.__setattr__(self, "currency", validate_currency(self.currency))

    def __add__(self, other: Money) -> Money:
        if self.currency != other.currency:
            raise MoneyError("cannot combine different currencies")
        return Money(self.amount + other.amount, self.currency)
