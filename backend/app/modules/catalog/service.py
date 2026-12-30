from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError, not_found
from app.modules.catalog.models import Category, Product, Warehouse
from app.modules.catalog.schemas import ProductIn, ProductOut, ProductPatch, WarehouseIn, WarehousePatch


def list_warehouses(db: Session, only: set[int] | None) -> list[Warehouse]:
    q = select(Warehouse).order_by(Warehouse.code)
    if only is not None:
        q = q.where(Warehouse.id.in_(only or {-1}))
    return list(db.scalars(q))


def create_warehouse(db: Session, data: WarehouseIn) -> Warehouse:
    if db.scalar(select(Warehouse).where(Warehouse.code == data.code)):
        raise AppError(409, "WAREHOUSE_EXISTS", "Склад з таким кодом уже існує")
    w = Warehouse(**data.model_dump())
    db.add(w)
    db.commit()
    return w


def patch_warehouse(db: Session, wid: int, data: WarehousePatch) -> Warehouse:
    w = db.get(Warehouse, wid)
    if w is None:
        raise not_found("Склад")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(w, k, v)
    db.commit()
    return w


def list_categories(db: Session) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.name)))


def create_category(db: Session, name: str) -> Category:
    if db.scalar(select(Category).where(Category.name == name)):
        raise AppError(409, "CATEGORY_EXISTS", "Така категорія вже існує")
    c = Category(name=name)
    db.add(c)
    db.commit()
    return c


def to_out(p: Product) -> ProductOut:
    out = ProductOut.model_validate(p)
    out.category_name = p.category.name if p.category else None
    return out


def list_products(db: Session, q: str | None, category_id: int | None, include_inactive: bool) -> list[Product]:
    stmt = select(Product).order_by(Product.name)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Product.name.ilike(like), Product.sku.ilike(like)))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    if not include_inactive:
        stmt = stmt.where(Product.is_active.is_(True))
    return list(db.scalars(stmt))


def create_product(db: Session, data: ProductIn) -> Product:
    if db.scalar(select(Product).where(Product.sku == data.sku)):
        raise AppError(409, "SKU_EXISTS", "Товар з таким артикулом уже існує")
    if data.category_id is not None and db.get(Category, data.category_id) is None:
        raise not_found("Категорію")
    p = Product(**data.model_dump())
    db.add(p)
    db.commit()
    return p


def patch_product(db: Session, pid: int, data: ProductPatch) -> Product:
    p = db.get(Product, pid)
    if p is None:
        raise not_found("Товар")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    db.commit()
    return p
