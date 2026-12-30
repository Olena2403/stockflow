"""Те, що модуль catalog надає іншим модулям: перевірку довідників без доступу до їх таблиць."""

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError, not_found
from app.modules.catalog.models import Product, Warehouse


@dataclass(frozen=True)
class ProductInfo:
    id: int
    sku: str
    name: str
    unit: str
    min_stock: Decimal
    category: str | None


class CatalogReader:
    def __init__(self, db: Session):
        self.db = db

    def active_warehouse(self, warehouse_id: int) -> str:
        w = self.db.get(Warehouse, warehouse_id)
        if w is None:
            raise not_found("Склад")
        if not w.is_active:
            raise AppError(409, "WAREHOUSE_INACTIVE", f"Склад {w.code} неактивний")
        return w.name

    def active_products(self, ids: set[int]) -> dict[int, ProductInfo]:
        rows = {p.id: p for p in self.db.scalars(select(Product).where(Product.id.in_(ids)))}
        missing = ids - rows.keys()
        if missing:
            raise not_found(f"Товар {min(missing)}")
        inactive = [p.sku for p in rows.values() if not p.is_active]
        if inactive:
            raise AppError(409, "PRODUCT_INACTIVE", f"Товар {inactive[0]} виведено з обігу")
        return {i: self._info(p) for i, p in rows.items()}

    def products(self, ids: set[int] | None = None) -> dict[int, ProductInfo]:
        q = select(Product)
        if ids is not None:
            q = q.where(Product.id.in_(ids or {-1}))
        return {p.id: self._info(p) for p in self.db.scalars(q)}

    def warehouses(self) -> dict[int, str]:
        return {w.id: w.name for w in self.db.scalars(select(Warehouse))}

    @staticmethod
    def _info(p: Product) -> ProductInfo:
        return ProductInfo(p.id, p.sku, p.name, p.unit, p.min_stock, p.category.name if p.category else None)
