from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base

Qty = Numeric(14, 3)


class StockBalance(Base):
    """Поточний залишок товару на складі. Змінюється лише разом із записом у журналі рухів."""

    __tablename__ = "stock_balances"
    __table_args__ = (
        CheckConstraint("quantity >= 0", name="ck_balance_quantity"),
        CheckConstraint("reserved >= 0 AND reserved <= quantity", name="ck_balance_reserved"),
    )

    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    quantity: Mapped[Decimal] = mapped_column(Qty, default=Decimal(0))
    reserved: Mapped[Decimal] = mapped_column(Qty, default=Decimal(0))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class StockOperation(Base):
    """Документ складської операції: надходження, списання або переміщення."""

    __tablename__ = "stock_operations"
    __table_args__ = (UniqueConstraint("user_id", "idempotency_key", name="uq_operation_idempotency"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[str] = mapped_column(String(12))
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"), index=True)
    target_warehouse_id: Mapped[int | None] = mapped_column(ForeignKey("warehouses.id"))
    document_no: Mapped[str | None] = mapped_column(String(50))
    reason: Mapped[str | None] = mapped_column(String(255))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    idempotency_key: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)

    lines: Mapped[list["OperationLine"]] = relationship(cascade="all, delete-orphan", order_by="OperationLine.id")


class OperationLine(Base):
    __tablename__ = "operation_lines"

    id: Mapped[int] = mapped_column(primary_key=True)
    operation_id: Mapped[int] = mapped_column(ForeignKey("stock_operations.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[Decimal] = mapped_column(Qty)


class StockMovement(Base):
    """Незмінний журнал рухів: кожна зміна кількості на складі – окремий рядок."""

    __tablename__ = "stock_movements"
    __table_args__ = (Index("ix_movements_wh_product", "warehouse_id", "product_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    operation_id: Mapped[int | None] = mapped_column(ForeignKey("stock_operations.id"))
    reservation_id: Mapped[int | None] = mapped_column(ForeignKey("reservations.id"))
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    kind: Mapped[str] = mapped_column(String(12))
    delta: Mapped[Decimal] = mapped_column(Qty)
    quantity_after: Mapped[Decimal] = mapped_column(Qty)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Reservation(Base):
    """Резерв товару під замовлення клієнта. Зарезервоване не можна списати чи перемістити."""

    __tablename__ = "reservations"
    __table_args__ = (UniqueConstraint("created_by", "idempotency_key", name="uq_reservation_idempotency"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[Decimal] = mapped_column(Qty)
    order_ref: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(10), default="ACTIVE")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    closed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    idempotency_key: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
