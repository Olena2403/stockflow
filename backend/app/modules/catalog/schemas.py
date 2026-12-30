from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class WarehouseIn(BaseModel):
    code: str = Field(min_length=2, max_length=20, pattern=r"^[A-Z0-9-]+$")
    name: str = Field(min_length=2, max_length=120)
    address: str | None = None


class WarehousePatch(BaseModel):
    name: str | None = None
    address: str | None = None
    is_active: bool | None = None


class WarehouseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    address: str | None
    is_active: bool


class CategoryIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class ProductIn(BaseModel):
    sku: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9._-]+$")
    name: str = Field(min_length=2, max_length=200)
    category_id: int | None = None
    unit: str = Field(default="pcs", pattern="^(pcs|kg|l|m|pack)$")
    min_stock: Decimal = Field(default=Decimal(0), ge=0)


class ProductPatch(BaseModel):
    name: str | None = None
    category_id: int | None = None
    min_stock: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    category_id: int | None
    category_name: str | None = None
    unit: str
    min_stock: Decimal
    is_active: bool
