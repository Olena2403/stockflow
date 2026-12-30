from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class LineIn(BaseModel):
    product_id: int
    quantity: Decimal


class OperationIn(BaseModel):
    type: str = Field(pattern="^(RECEIPT|WRITE_OFF|TRANSFER)$")
    warehouse_id: int
    target_warehouse_id: int | None = None
    document_no: str | None = Field(default=None, max_length=50)
    reason: str | None = Field(default=None, max_length=255)
    lines: list[LineIn] = Field(max_length=200)


class LineOut(BaseModel):
    product_id: int
    sku: str
    name: str
    unit: str
    quantity: Decimal


class OperationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: str
    warehouse_id: int
    warehouse_name: str = ""
    target_warehouse_id: int | None
    target_warehouse_name: str | None = None
    document_no: str | None
    reason: str | None
    user_id: int
    user_name: str = ""
    created_at: datetime
    lines: list[LineOut] = []


class BalanceOut(BaseModel):
    warehouse_id: int
    warehouse_name: str
    product_id: int
    sku: str
    name: str
    category: str | None
    unit: str
    quantity: Decimal
    reserved: Decimal
    available: Decimal
    min_stock: Decimal
    low: bool


class MovementOut(BaseModel):
    id: int
    created_at: datetime
    kind: str
    warehouse_id: int
    warehouse_name: str
    product_id: int
    sku: str
    delta: Decimal
    quantity_after: Decimal
    operation_id: int | None
    reservation_id: int | None


class ReservationIn(BaseModel):
    warehouse_id: int
    product_id: int
    quantity: Decimal
    order_ref: str = Field(min_length=2, max_length=50)


class ReservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    warehouse_id: int
    warehouse_name: str = ""
    product_id: int
    sku: str = ""
    product_name: str = ""
    unit: str = ""
    quantity: Decimal
    order_ref: str
    status: str
    created_at: datetime
    closed_at: datetime | None
