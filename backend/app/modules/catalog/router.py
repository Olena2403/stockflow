from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth.interfaces import User, allowed_warehouses, current_user, require_roles
from app.modules.catalog import service
from app.modules.catalog.schemas import (
    CategoryIn,
    CategoryOut,
    ProductIn,
    ProductOut,
    ProductPatch,
    WarehouseIn,
    WarehouseOut,
    WarehousePatch,
)

router = APIRouter(tags=["catalog"])
admin_only = require_roles("ADMIN")
catalog_editors = require_roles("ADMIN", "MANAGER")


@router.get("/warehouses", response_model=list[WarehouseOut])
def list_warehouses(all: bool = False, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Склади, доступні користувачу. all=true – усі склади (потрібно для вибору складу призначення)."""
    return service.list_warehouses(db, None if all else allowed_warehouses(db, user))


@router.post("/warehouses", response_model=WarehouseOut, status_code=201)
def create_warehouse(body: WarehouseIn, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return service.create_warehouse(db, body)


@router.patch("/warehouses/{warehouse_id}", response_model=WarehouseOut)
def patch_warehouse(
    warehouse_id: int, body: WarehousePatch, db: Session = Depends(get_db), _: User = Depends(admin_only)
):
    return service.patch_warehouse(db, warehouse_id, body)


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db), _: User = Depends(current_user)):
    return service.list_categories(db)


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(body: CategoryIn, db: Session = Depends(get_db), _: User = Depends(catalog_editors)):
    return service.create_category(db, body.name)


@router.get("/products", response_model=list[ProductOut])
def list_products(
    q: str | None = None,
    category_id: int | None = None,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    _: User = Depends(current_user),
):
    return [service.to_out(p) for p in service.list_products(db, q, category_id, include_inactive)]


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(body: ProductIn, db: Session = Depends(get_db), _: User = Depends(catalog_editors)):
    return service.to_out(service.create_product(db, body))


@router.patch("/products/{product_id}", response_model=ProductOut)
def patch_product(
    product_id: int, body: ProductPatch, db: Session = Depends(get_db), _: User = Depends(catalog_editors)
):
    return service.to_out(service.patch_product(db, product_id, body))
