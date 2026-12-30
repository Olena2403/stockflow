"""Правила складського обліку без бази даних і HTTP – їх легко перевіряти модульними тестами."""

from dataclasses import dataclass
from decimal import Decimal

OPERATION_TYPES = ("RECEIPT", "WRITE_OFF", "TRANSFER")


class StockRuleError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class Balance:
    quantity: Decimal
    reserved: Decimal

    @property
    def available(self) -> Decimal:
        return self.quantity - self.reserved


def check_quantity(qty: Decimal, unit: str, sku: str) -> None:
    if qty <= 0:
        raise StockRuleError("QUANTITY_INVALID", f"Кількість для {sku} має бути більшою за нуль")
    if unit in ("pcs", "pack") and qty != qty.to_integral_value():
        raise StockRuleError("QUANTITY_INVALID", f"Товар {sku} обліковується в цілих одиницях")
    if qty.as_tuple().exponent < -3:
        raise StockRuleError("QUANTITY_INVALID", f"Для {sku} допускається не більше 3 знаків після коми")


def check_lines(product_ids: list[int]) -> None:
    if not product_ids:
        raise StockRuleError("NO_LINES", "Документ має містити хоча б один рядок")
    if len(product_ids) != len(set(product_ids)):
        raise StockRuleError("DUPLICATE_LINE", "Кожен товар має бути в документі лише один раз")


def check_operation(op_type: str, warehouse_id: int, target_id: int | None, reason: str | None) -> None:
    if op_type not in OPERATION_TYPES:
        raise StockRuleError("TYPE_INVALID", "Невідомий тип операції")
    if op_type == "TRANSFER":
        if target_id is None:
            raise StockRuleError("TARGET_REQUIRED", "Для переміщення вкажіть склад призначення")
        if target_id == warehouse_id:
            raise StockRuleError("SAME_WAREHOUSE", "Склад призначення збігається зі складом відправлення")
    elif target_id is not None:
        raise StockRuleError("TARGET_NOT_ALLOWED", "Склад призначення вказується лише для переміщення")
    if op_type == "WRITE_OFF" and (reason is None or len(reason.strip()) < 3):
        raise StockRuleError("REASON_REQUIRED", "Для списання вкажіть причину")


def take(balance: Balance, qty: Decimal, sku: str) -> None:
    """Зменшує кількість. Зарезервований товар взяти не можна."""
    if balance.available < qty:
        raise StockRuleError(
            "INSUFFICIENT_STOCK",
            f"Недостатньо товару {sku}: доступно {_fmt(balance.available)}, потрібно {_fmt(qty)}",
        )
    balance.quantity -= qty


def put(balance: Balance, qty: Decimal) -> None:
    balance.quantity += qty


def reserve(balance: Balance, qty: Decimal, sku: str) -> None:
    if balance.available < qty:
        raise StockRuleError(
            "INSUFFICIENT_STOCK",
            f"Недостатньо товару {sku} для резерву: доступно {_fmt(balance.available)}, потрібно {_fmt(qty)}",
        )
    balance.reserved += qty


def release(balance: Balance, qty: Decimal) -> None:
    balance.reserved -= qty


def issue_reserved(balance: Balance, qty: Decimal) -> None:
    """Відвантаження зарезервованого: зменшуються і резерв, і кількість."""
    balance.reserved -= qty
    balance.quantity -= qty


def is_low(available: Decimal, min_stock: Decimal) -> bool:
    return min_stock > 0 and available < min_stock


def _fmt(x: Decimal) -> str:
    return f"{x.normalize():f}"
