from decimal import Decimal as D

import pytest

from app.modules.inventory import domain
from app.modules.inventory.domain import Balance, StockRuleError


def test_take_respects_reserved():
    b = Balance(D(10), D(4))
    domain.take(b, D(6), "X")
    assert b.quantity == D(4)
    with pytest.raises(StockRuleError) as e:
        domain.take(b, D(1), "X")
    assert e.value.code == "INSUFFICIENT_STOCK"


def test_reserve_and_issue():
    b = Balance(D(10), D(0))
    domain.reserve(b, D(7), "X")
    assert b.available == D(3)
    with pytest.raises(StockRuleError):
        domain.reserve(b, D(4), "X")
    domain.issue_reserved(b, D(7))
    assert (b.quantity, b.reserved) == (D(3), D(0))


@pytest.mark.parametrize(
    "qty,unit,ok",
    [
        (D("1"), "pcs", True),
        (D("1.5"), "pcs", False),
        (D("1.5"), "m", True),
        (D("0"), "m", False),
        (D("-2"), "kg", False),
        (D("0.0001"), "kg", False),
    ],
)
def test_quantity_rules(qty, unit, ok):
    if ok:
        domain.check_quantity(qty, unit, "X")
    else:
        with pytest.raises(StockRuleError):
            domain.check_quantity(qty, unit, "X")


def test_operation_rules():
    domain.check_operation("RECEIPT", 1, None, None)
    domain.check_operation("TRANSFER", 1, 2, None)
    for args, code in [
        (("TRANSFER", 1, None, None), "TARGET_REQUIRED"),
        (("TRANSFER", 1, 1, None), "SAME_WAREHOUSE"),
        (("RECEIPT", 1, 2, None), "TARGET_NOT_ALLOWED"),
        (("WRITE_OFF", 1, None, " "), "REASON_REQUIRED"),
    ]:
        with pytest.raises(StockRuleError) as e:
            domain.check_operation(*args)
        assert e.value.code == code


def test_duplicate_lines():
    with pytest.raises(StockRuleError):
        domain.check_lines([1, 2, 1])
    with pytest.raises(StockRuleError):
        domain.check_lines([])


def test_low_stock():
    assert domain.is_low(D(5), D(10))
    assert not domain.is_low(D(10), D(10))
    assert not domain.is_low(D(0), D(0))
