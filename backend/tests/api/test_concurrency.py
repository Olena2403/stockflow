"""Перевірка, що паралельні списання не роблять залишок від'ємним (лише PostgreSQL)."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D

import pytest

from app.core.db import is_postgres
from tests.conftest import auth, receipt, stock_of

pytestmark = pytest.mark.skipif(not is_postgres(), reason="блокування рядків перевіряється лише на PostgreSQL")


def test_parallel_write_offs(client, world):
    receipt(client, world.keeper, world.w1.id, [(world.lamp.id, 10)])
    body = {
        "type": "WRITE_OFF",
        "warehouse_id": world.w1.id,
        "reason": "Тест паралельності",
        "lines": [{"product_id": world.lamp.id, "quantity": 1}],
    }
    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(
            pool.map(
                lambda _: client.post("/api/v1/operations", headers=auth(world.keeper), json=body).status_code,
                range(20),
            )
        )
    assert codes.count(201) == 10 and codes.count(409) == 10
    assert D(stock_of(client, world.keeper, world.w1.id, world.lamp.id)["quantity"]) == 0


def test_parallel_same_idempotency_key(client, world):
    def post(_):
        return receipt(client, world.keeper, world.w1.id, [(world.lamp.id, 5)], key="same-key").json()["id"]

    with ThreadPoolExecutor(max_workers=6) as pool:
        ids = set(pool.map(post, range(6)))
    assert len(ids) == 1
    assert D(stock_of(client, world.keeper, world.w1.id, world.lamp.id)["quantity"]) == 5
