"""S-2 unit tests: shared money, numbering, pagination, events (INV-02, INV-07)."""

from decimal import Decimal

import pytest

from app.core.errors import AppError
from app.shared.events import current_correlation_id, new_correlation_id
from app.shared.money import Money, MoneyError, to_decimal, validate_currency
from app.shared.numbering import normalize_code
from app.shared.pagination import PageParams, meta_for


def test_money_rejects_float_and_requires_currency() -> None:
    with pytest.raises(MoneyError):
        to_decimal(1.5)  # type: ignore[arg-type]
    with pytest.raises(MoneyError):
        Money(Decimal("1"), "idr")
    with pytest.raises(MoneyError):
        validate_currency("RUPIAH")
    m = Money(Decimal("100.50"), "IDR")
    assert (m + Money(Decimal("0.50"), "IDR")).amount == Decimal("101.00")
    with pytest.raises(MoneyError):
        _ = m + Money(Decimal("1"), "USD")


def test_normalize_code_and_pagination() -> None:
    assert normalize_code(" itm-001 ") == "ITM-001"
    with pytest.raises(AppError):
        normalize_code("   ")
    params = PageParams(page=2, page_size=25)
    assert params.offset == 25 and params.limit == 25
    meta = meta_for(60, params, {"q": "x"})
    assert meta["page"] == 2
    assert meta["page_size"] == 25
    assert meta["total"] == 60
    assert meta["filters_applied"] == {"q": "x"}
    assert isinstance(meta["as_of"], str)


def test_correlation_helpers() -> None:
    cid = new_correlation_id()
    assert len(cid) == 36
    assert isinstance(current_correlation_id(), str)
