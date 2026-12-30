"""Спільні фікстури тестів.

За замовчуванням тести працюють з SQLite-файлом; у CI – з PostgreSQL (змінна DATABASE_URL).
"""

import os
from decimal import Decimal
from itertools import count

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.db import SessionLocal, engine  # noqa: E402
from app.core.security import create_token, hash_password  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import load_all_models  # noqa: E402
from app.modules.auth.models import User, UserWarehouse  # noqa: E402
from app.modules.catalog.models import Category, Product, Warehouse  # noqa: E402

PASSWORD_HASH = hash_password("password123")
_seq = count(1)
Base = load_all_models()


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _clean():
    yield
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())


@pytest.fixture
def db():
    with SessionLocal() as s:
        yield s


@pytest.fixture
def client():
    with TestClient(create_app()) as c:
        yield c


def make_user(db, role: str, warehouses: list[int] | None = None, **kw) -> User:
    n = next(_seq)
    u = User(
        email=kw.get("email", f"user{n}@test.ua"),
        full_name=kw.get("full_name", f"Користувач {n}"),
        password_hash=PASSWORD_HASH,
        role=role,
        is_active=kw.get("is_active", True),
    )
    db.add(u)
    db.flush()
    for w in warehouses or []:
        db.add(UserWarehouse(user_id=u.id, warehouse_id=w))
    db.commit()
    return u


def auth(user: User) -> dict:
    return {"Authorization": f"Bearer {create_token(user.id, user.role, 'access')}"}


@pytest.fixture
def world(db):
    """Два склади, два товари, користувачі всіх ролей."""
    w1 = Warehouse(code="KY-MAIN", name="Центральний склад")
    w2 = Warehouse(code="LV-01", name="Склад Львів")
    cat = Category(name="Електротовари")
    db.add_all([w1, w2, cat])
    db.flush()
    cable = Product(sku="EL-001", name="Кабель ВВГ 3х2.5", category_id=cat.id, unit="m", min_stock=Decimal(100))
    lamp = Product(sku="EL-002", name="Лампа LED 10W", category_id=cat.id, unit="pcs", min_stock=Decimal(20))
    db.add_all([cable, lamp])
    db.commit()

    class W:
        pass

    w = W()
    w.w1, w.w2, w.cable, w.lamp = w1, w2, cable, lamp
    w.admin = make_user(db, "ADMIN")
    w.manager = make_user(db, "MANAGER")
    w.keeper = make_user(db, "STOREKEEPER", [w1.id])
    w.keeper2 = make_user(db, "STOREKEEPER", [w2.id])
    return w


def receipt(client, user, warehouse_id, lines, key=None):
    headers = auth(user) | ({"Idempotency-Key": key} if key else {})
    return client.post(
        "/api/v1/operations",
        headers=headers,
        json={
            "type": "RECEIPT",
            "warehouse_id": warehouse_id,
            "document_no": "ПН-1",
            "lines": [{"product_id": p, "quantity": str(q)} for p, q in lines],
        },
    )


def stock_of(client, user, warehouse_id, product_id) -> dict:
    rows = client.get(f"/api/v1/stock?warehouse_id={warehouse_id}", headers=auth(user)).json()
    return next(r for r in rows if r["product_id"] == product_id)
