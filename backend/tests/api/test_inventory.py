from decimal import Decimal as D

from tests.conftest import auth, receipt, stock_of


def test_s3_receipt(client, world):
    """С-3: комірник оформлює надходження – залишки зростають, у журналі є рухи."""
    r = receipt(client, world.keeper, world.w1.id, [(world.cable.id, "250.5"), (world.lamp.id, 40)])
    assert r.status_code == 201, r.text
    op = r.json()
    assert op["type"] == "RECEIPT" and len(op["lines"]) == 2
    assert D(stock_of(client, world.keeper, world.w1.id, world.cable.id)["quantity"]) == D("250.5")
    mv = client.get(f"/api/v1/movements?product_id={world.cable.id}", headers=auth(world.keeper)).json()
    assert mv[0]["delta"] == "250.500" and mv[0]["quantity_after"] == "250.500"


def test_receipt_idempotent(client, world):
    r1 = receipt(client, world.keeper, world.w1.id, [(world.lamp.id, 10)], key="abc-1")
    r2 = receipt(client, world.keeper, world.w1.id, [(world.lamp.id, 10)], key="abc-1")
    assert (r1.status_code, r2.status_code) == (201, 200)
    assert r1.json()["id"] == r2.json()["id"]
    assert D(stock_of(client, world.admin, world.w1.id, world.lamp.id)["quantity"]) == 10


def test_keeper_cannot_touch_foreign_warehouse(client, world):
    r = receipt(client, world.keeper, world.w2.id, [(world.lamp.id, 1)])
    assert r.status_code == 403 and r.json()["error"] == "WAREHOUSE_FORBIDDEN"
    receipt(client, world.admin, world.w2.id, [(world.lamp.id, 5)])
    assert client.get(f"/api/v1/stock?warehouse_id={world.w2.id}", headers=auth(world.keeper)).json() == []


def test_manager_cannot_post_operations(client, world):
    assert receipt(client, world.manager, world.w1.id, [(world.lamp.id, 1)]).status_code == 403


def test_fractional_pcs_rejected(client, world):
    r = receipt(client, world.keeper, world.w1.id, [(world.lamp.id, "1.5")])
    assert r.status_code == 422 and r.json()["error"] == "QUANTITY_INVALID"


def test_write_off(client, world):
    receipt(client, world.keeper, world.w1.id, [(world.lamp.id, 10)])
    body = {"type": "WRITE_OFF", "warehouse_id": world.w1.id, "lines": [{"product_id": world.lamp.id, "quantity": 3}]}
    r = client.post("/api/v1/operations", headers=auth(world.keeper), json=body)
    assert r.status_code == 422 and r.json()["error"] == "REASON_REQUIRED"
    r = client.post("/api/v1/operations", headers=auth(world.keeper), json=body | {"reason": "Брак"})
    assert r.status_code == 201
    assert D(stock_of(client, world.keeper, world.w1.id, world.lamp.id)["quantity"]) == 7


def test_s4_transfer(client, world):
    """С-4: переміщення між складами – одна операція, два рухи, сума не змінюється."""
    receipt(client, world.keeper, world.w1.id, [(world.cable.id, 300)])
    r = client.post(
        "/api/v1/operations",
        headers=auth(world.keeper),
        json={
            "type": "TRANSFER",
            "warehouse_id": world.w1.id,
            "target_warehouse_id": world.w2.id,
            "document_no": "ПМ-1",
            "lines": [{"product_id": world.cable.id, "quantity": 120}],
        },
    )
    assert r.status_code == 201, r.text
    assert D(stock_of(client, world.admin, world.w1.id, world.cable.id)["quantity"]) == 180
    assert D(stock_of(client, world.admin, world.w2.id, world.cable.id)["quantity"]) == 120
    ops = client.get(f"/api/v1/operations?warehouse_id={world.w2.id}", headers=auth(world.keeper2)).json()
    assert [o["type"] for o in ops] == ["TRANSFER"]


def test_transfer_shortage_is_atomic(client, world):
    receipt(client, world.keeper, world.w1.id, [(world.cable.id, 50), (world.lamp.id, 5)])
    r = client.post(
        "/api/v1/operations",
        headers=auth(world.keeper),
        json={
            "type": "TRANSFER",
            "warehouse_id": world.w1.id,
            "target_warehouse_id": world.w2.id,
            "lines": [{"product_id": world.cable.id, "quantity": 10}, {"product_id": world.lamp.id, "quantity": 6}],
        },
    )
    assert r.status_code == 409 and r.json()["error"] == "INSUFFICIENT_STOCK"
    assert D(stock_of(client, world.admin, world.w1.id, world.cable.id)["quantity"]) == 50
    assert len(client.get("/api/v1/operations", headers=auth(world.admin)).json()) == 1


def test_s5_reservation_and_issue(client, world):
    """С-5: менеджер резервує товар під замовлення, комірник відвантажує."""
    receipt(client, world.keeper, world.w1.id, [(world.lamp.id, 10)])
    r = client.post(
        "/api/v1/reservations",
        headers=auth(world.manager),
        json={"warehouse_id": world.w1.id, "product_id": world.lamp.id, "quantity": 8, "order_ref": "ЗМ-1"},
    )
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    s = stock_of(client, world.keeper, world.w1.id, world.lamp.id)
    assert (D(s["reserved"]), D(s["available"])) == (8, 2)
    # зарезервоване не можна списати
    r = client.post(
        "/api/v1/operations",
        headers=auth(world.keeper),
        json={
            "type": "WRITE_OFF",
            "warehouse_id": world.w1.id,
            "reason": "Брак",
            "lines": [{"product_id": world.lamp.id, "quantity": 3}],
        },
    )
    assert r.status_code == 409
    # резерв більше доступного
    r = client.post(
        "/api/v1/reservations",
        headers=auth(world.manager),
        json={"warehouse_id": world.w1.id, "product_id": world.lamp.id, "quantity": 3, "order_ref": "ЗМ-2"},
    )
    assert r.status_code == 409
    assert client.post(f"/api/v1/reservations/{rid}/issue", headers=auth(world.keeper2)).status_code == 403
    r = client.post(f"/api/v1/reservations/{rid}/issue", headers=auth(world.keeper))
    assert r.status_code == 200 and r.json()["status"] == "ISSUED"
    s = stock_of(client, world.keeper, world.w1.id, world.lamp.id)
    assert (D(s["quantity"]), D(s["reserved"])) == (2, 0)
    assert client.post(f"/api/v1/reservations/{rid}/release", headers=auth(world.manager)).status_code == 409


def test_release_reservation(client, world):
    receipt(client, world.keeper, world.w1.id, [(world.lamp.id, 10)])
    rid = client.post(
        "/api/v1/reservations",
        headers=auth(world.manager),
        json={"warehouse_id": world.w1.id, "product_id": world.lamp.id, "quantity": 4, "order_ref": "ЗМ-3"},
    ).json()["id"]
    r = client.post(f"/api/v1/reservations/{rid}/release", headers=auth(world.manager))
    assert r.json()["status"] == "RELEASED"
    s = stock_of(client, world.keeper, world.w1.id, world.lamp.id)
    assert (D(s["quantity"]), D(s["reserved"])) == (10, 0)
