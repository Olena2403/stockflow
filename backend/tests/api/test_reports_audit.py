from tests.conftest import auth, receipt


def test_s6_reports_and_low_stock(client, world):
    """С-6: менеджер переглядає звіт, бачить товари нижче мінімуму, вивантажує CSV."""
    receipt(client, world.keeper, world.w1.id, [(world.cable.id, 500), (world.lamp.id, 5)])
    rows = client.get("/api/v1/reports/stock", headers=auth(world.manager)).json()
    assert {r["sku"]: r["low"] for r in rows} == {"EL-001": False, "EL-002": True}
    low = client.get("/api/v1/reports/stock?low_only=true", headers=auth(world.manager)).json()
    assert [r["sku"] for r in low] == ["EL-002"]
    r = client.get("/api/v1/reports/stock?format=csv", headers=auth(world.manager))
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "Артикул;Товар" in r.text and "EL-001" in r.text
    mv = client.get("/api/v1/reports/movements", headers=auth(world.manager)).json()
    assert {m["sku"]: m["incoming"] for m in mv} == {"EL-001": "500.000", "EL-002": "5.000"}
    s = client.get("/api/v1/reports/summary", headers=auth(world.manager)).json()
    assert s["low_stock"] == 1 and s["operations_today"] == 1


def test_keeper_report_scoped(client, world):
    receipt(client, world.admin, world.w2.id, [(world.lamp.id, 5)])
    assert client.get("/api/v1/reports/stock", headers=auth(world.keeper)).json() == []
    assert client.get("/api/v1/reports/movements", headers=auth(world.keeper)).status_code == 403


def test_audit_log(client, world):
    receipt(client, world.keeper, world.w1.id, [(world.lamp.id, 5)])
    assert client.get("/api/v1/audit", headers=auth(world.manager)).status_code == 403
    rows = client.get("/api/v1/audit", headers=auth(world.admin)).json()
    assert rows[0]["action"] == "POST /api/v1/operations" and rows[0]["status"] == 201
    assert rows[0]["user_id"] == world.keeper.id


def test_health(client):
    assert client.get("/health/live").json()["status"] == "ok"
