"""Доступ до таблиць залишків. Блокування рядків захищає від одночасних змін одного залишку."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.db import is_postgres
from app.modules.inventory.models import StockBalance


def lock_balances(db: Session, keys: list[tuple[int, int]]) -> dict[tuple[int, int], StockBalance]:
    """Повертає рядки залишків (склад, товар) із блокуванням FOR UPDATE.

    Відсутні рядки спершу створюються з нульовим залишком. Ключі сортуються,
    щоб дві транзакції блокували рядки в однаковому порядку і не потрапляли у взаємне блокування.
    """
    keys = sorted(set(keys))
    if is_postgres():
        stmt = (
            pg_insert(StockBalance)
            .values([{"warehouse_id": w, "product_id": p, "quantity": 0, "reserved": 0} for w, p in keys])
            .on_conflict_do_nothing()
        )
        db.execute(stmt)
    else:
        for w, p in keys:
            if db.get(StockBalance, (w, p)) is None:
                db.add(StockBalance(warehouse_id=w, product_id=p, quantity=Decimal(0), reserved=Decimal(0)))
        db.flush()
    result = {}
    for w, p in keys:
        row = db.scalar(
            select(StockBalance).where(StockBalance.warehouse_id == w, StockBalance.product_id == p).with_for_update()
        )
        result[(w, p)] = row
    return result
