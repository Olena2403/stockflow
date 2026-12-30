from decimal import Decimal

from pydantic import BaseModel


class StockRow(BaseModel):
    warehouse: str
    sku: str
    name: str
    category: str | None
    unit: str
    quantity: Decimal
    reserved: Decimal
    available: Decimal
    min_stock: Decimal
    low: bool


class MovementRow(BaseModel):
    warehouse: str
    sku: str
    name: str
    unit: str
    incoming: Decimal
    outgoing: Decimal
    net: Decimal


class Summary(BaseModel):
    products: int
    warehouses: int
    low_stock: int
    operations_today: int
    active_reservations: int
