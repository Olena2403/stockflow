from tests.conftest import auth


def test_login_and_me(client, world):
    r = client.post("/api/v1/auth/login", json={"email": world.keeper.email, "password": "password123"})
    assert r.status_code == 200
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"}).json()
    assert me["role"] == "STOREKEEPER" and me["warehouse_ids"] == [world.w1.id]


def test_wrong_password(client, world):
    r = client.post("/api/v1/auth/login", json={"email": world.admin.email, "password": "nope"})
    assert r.status_code == 401
    assert set(r.json()) >= {"error", "message", "request_id"}


def test_no_token(client, world):
    assert client.get("/api/v1/stock").status_code == 401


def test_s1_admin_creates_warehouse_and_keeper(client, world):
    """С-1: адміністратор створює склад і комірника, закріплює склад за ним."""
    r = client.post(
        "/api/v1/warehouses",
        headers=auth(world.admin),
        json={"code": "DN-01", "name": "Склад Дніпро", "address": "м. Дніпро"},
    )
    assert r.status_code == 201
    wid = r.json()["id"]
    r = client.post(
        "/api/v1/users",
        headers=auth(world.admin),
        json={
            "email": "new.keeper@test.ua",
            "full_name": "Олег Коваль",
            "password": "password123",
            "role": "STOREKEEPER",
            "warehouse_ids": [wid],
        },
    )
    assert r.status_code == 201 and r.json()["warehouse_ids"] == [wid]
    r = client.post("/api/v1/auth/login", json={"email": "new.keeper@test.ua", "password": "password123"})
    assert r.status_code == 200


def test_only_admin_manages_warehouses(client, world):
    for u in (world.manager, world.keeper):
        r = client.post("/api/v1/warehouses", headers=auth(u), json={"code": "X-1", "name": "X"})
        assert r.status_code == 403


def test_duplicate_warehouse_code(client, world):
    r = client.post("/api/v1/warehouses", headers=auth(world.admin), json={"code": "KY-MAIN", "name": "Дубль"})
    assert r.status_code == 409


def test_s2_manager_adds_product(client, world):
    """С-2: менеджер додає товар у каталог; повторний артикул відхиляється."""
    body = {"sku": "TL-001", "name": "Дриль ударна", "unit": "pcs", "min_stock": "5"}
    r = client.post("/api/v1/products", headers=auth(world.manager), json=body)
    assert r.status_code == 201
    assert client.post("/api/v1/products", headers=auth(world.manager), json=body).status_code == 409
    assert client.post("/api/v1/products", headers=auth(world.keeper), json=body | {"sku": "TL-002"}).status_code == 403
    found = client.get("/api/v1/products?q=Дриль", headers=auth(world.keeper)).json()
    assert [p["sku"] for p in found] == ["TL-001"]


def test_inactive_product_hidden(client, world):
    client.patch(f"/api/v1/products/{world.lamp.id}", headers=auth(world.admin), json={"is_active": False})
    skus = [p["sku"] for p in client.get("/api/v1/products", headers=auth(world.keeper)).json()]
    assert "EL-002" not in skus
