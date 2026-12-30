"""Те, що модуль inventory надає іншим модулям (звітам): лише читання."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.inventory.models import Reservation, StockBalance, StockMovement, StockOperation


@dataclass(frozen=True)
class BalanceRow:
    warehouse_id: int
    product_id: int
    quantity: Decimal
    reserved: Decimal


@dataclass(frozen=True)
class MovementTotal:
    warehouse_id: int
    product_id: int
    incoming: Decimal
    outgoing: Decimal


class StockReader:
    def __init__(self, db: Session):
        self.db = db

    def balances(self, warehouse_ids: set[int] | None) -> list[BalanceRow]:
        q = select(StockBalance)
        if warehouse_ids is not None:
            q = q.where(StockBalance.warehouse_id.in_(warehouse_ids or {-1}))
        return [BalanceRow(b.warehouse_id, b.product_id, b.quantity, b.reserved) for b in self.db.scalars(q)]

    def movement_totals(
        self, date_from: datetime, date_to: datetime, warehouse_ids: set[int] | None
    ) -> list[MovementTotal]:
        incoming = (
            func.sum(func.greatest(StockMovement.delta, 0))
            if self._pg()
            else func.sum(func.max(StockMovement.delta, 0))
        )
        outgoing = (
            func.sum(func.least(StockMovement.delta, 0)) if self._pg() else func.sum(func.min(StockMovement.delta, 0))
        )
        q = (
            select(StockMovement.warehouse_id, StockMovement.product_id, incoming, outgoing)
            .where(StockMovement.created_at >= date_from, StockMovement.created_at < date_to)
            .group_by(StockMovement.warehouse_id, StockMovement.product_id)
        )
        if warehouse_ids is not None:
            q = q.where(StockMovement.warehouse_id.in_(warehouse_ids or {-1}))
        return [MovementTotal(w, p, Decimal(i or 0), -Decimal(o or 0)) for w, p, i, o in self.db.execute(q)]

    def operations_since(self, since: datetime) -> int:
        return self.db.scalar(select(func.count(StockOperation.id)).where(StockOperation.created_at >= since)) or 0

    def active_reservations(self) -> int:
        return self.db.scalar(select(func.count(Reservation.id)).where(Reservation.status == "ACTIVE")) or 0

    def _pg(self) -> bool:
        return self.db.get_bind().dialect.name == "postgresql"
