from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError, not_found
from app.modules.auth.interfaces import User, allowed_warehouses, require_warehouse
from app.modules.catalog.interfaces import CatalogReader
from app.modules.inventory import domain, repository
from app.modules.inventory.models import OperationLine, Reservation, StockBalance, StockMovement, StockOperation
from app.modules.inventory.schemas import (
    BalanceOut,
    LineOut,
    MovementOut,
    OperationIn,
    OperationOut,
    ReservationIn,
    ReservationOut,
)


def _rule(e: domain.StockRuleError) -> AppError:
    status = 409 if e.code == "INSUFFICIENT_STOCK" else 422
    return AppError(status, e.code, e.message)


def _movement(db: Session, kind: str, w: int, p: int, delta: Decimal, bal: StockBalance, **ref) -> None:
    db.add(StockMovement(kind=kind, warehouse_id=w, product_id=p, delta=delta, quantity_after=bal.quantity, **ref))


# ---------- операції ----------


def create_operation(db: Session, user: User, data: OperationIn, idem_key: str | None) -> tuple[StockOperation, bool]:
    """Проводить документ. Повертає (операція, створена_зараз)."""
    if idem_key:
        existing = db.scalar(
            select(StockOperation).where(StockOperation.user_id == user.id, StockOperation.idempotency_key == idem_key)
        )
        if existing:
            return existing, False
    require_warehouse(db, user, data.warehouse_id)
    catalog = CatalogReader(db)
    try:
        domain.check_operation(data.type, data.warehouse_id, data.target_warehouse_id, data.reason)
        domain.check_lines([ln.product_id for ln in data.lines])
    except domain.StockRuleError as e:
        raise _rule(e) from e
    catalog.active_warehouse(data.warehouse_id)
    if data.target_warehouse_id:
        catalog.active_warehouse(data.target_warehouse_id)
    products = catalog.active_products({ln.product_id for ln in data.lines})

    op = StockOperation(
        type=data.type,
        warehouse_id=data.warehouse_id,
        target_warehouse_id=data.target_warehouse_id,
        document_no=data.document_no,
        reason=data.reason,
        user_id=user.id,
        idempotency_key=idem_key,
    )
    db.add(op)
    try:
        for ln in data.lines:
            domain.check_quantity(ln.quantity, products[ln.product_id].unit, products[ln.product_id].sku)
        keys = [(data.warehouse_id, ln.product_id) for ln in data.lines]
        if data.target_warehouse_id:
            keys += [(data.target_warehouse_id, ln.product_id) for ln in data.lines]
        balances = repository.lock_balances(db, keys)
        db.flush()
        for ln in data.lines:
            sku = products[ln.product_id].sku
            op.lines.append(OperationLine(product_id=ln.product_id, quantity=ln.quantity))
            src = balances[(data.warehouse_id, ln.product_id)]
            b = domain.Balance(src.quantity, src.reserved)
            if data.type == "RECEIPT":
                domain.put(b, ln.quantity)
                src.quantity = b.quantity
                _movement(db, "RECEIPT", data.warehouse_id, ln.product_id, ln.quantity, src, operation_id=op.id)
                continue
            domain.take(b, ln.quantity, sku)
            src.quantity = b.quantity
            _movement(db, data.type, data.warehouse_id, ln.product_id, -ln.quantity, src, operation_id=op.id)
            if data.type == "TRANSFER":
                dst = balances[(data.target_warehouse_id, ln.product_id)]
                dst.quantity = dst.quantity + ln.quantity
                _movement(db, "TRANSFER", data.target_warehouse_id, ln.product_id, ln.quantity, dst, operation_id=op.id)
        db.commit()
    except domain.StockRuleError as e:
        db.rollback()
        raise _rule(e) from e
    except IntegrityError:
        db.rollback()
        if idem_key:
            existing = db.scalar(
                select(StockOperation).where(
                    StockOperation.user_id == user.id, StockOperation.idempotency_key == idem_key
                )
            )
            if existing:
                return existing, False
        raise
    return op, True


def operation_out(db: Session, op: StockOperation) -> OperationOut:
    catalog = CatalogReader(db)
    whs = catalog.warehouses()
    prods = catalog.products({ln.product_id for ln in op.lines})
    out = OperationOut.model_validate(
        {c: getattr(op, c) for c in OperationOut.model_fields if hasattr(op, c) and c != "lines"}
    )
    out.warehouse_name = whs.get(op.warehouse_id, "")
    out.target_warehouse_name = whs.get(op.target_warehouse_id) if op.target_warehouse_id else None
    u = db.get(User, op.user_id)
    out.user_name = u.full_name if u else ""
    out.lines = [
        LineOut(
            product_id=ln.product_id,
            sku=prods[ln.product_id].sku,
            name=prods[ln.product_id].name,
            unit=prods[ln.product_id].unit,
            quantity=ln.quantity,
        )
        for ln in op.lines
    ]
    return out


def list_operations(
    db: Session, user: User, warehouse_id: int | None, op_type: str | None, limit: int = 100
) -> list[StockOperation]:
    q = select(StockOperation).order_by(StockOperation.created_at.desc(), StockOperation.id.desc()).limit(limit)
    allowed = allowed_warehouses(db, user)
    if warehouse_id:
        if allowed is not None and warehouse_id not in allowed:
            return []
        q = q.where(
            (StockOperation.warehouse_id == warehouse_id) | (StockOperation.target_warehouse_id == warehouse_id)
        )
    elif allowed is not None:
        q = q.where(
            StockOperation.warehouse_id.in_(allowed or {-1}) | StockOperation.target_warehouse_id.in_(allowed or {-1})
        )
    if op_type:
        q = q.where(StockOperation.type == op_type)
    return list(db.scalars(q))


def get_operation(db: Session, user: User, op_id: int) -> StockOperation:
    op = db.get(StockOperation, op_id)
    if op is None:
        raise not_found("Операцію")
    allowed = allowed_warehouses(db, user)
    if allowed is not None and op.warehouse_id not in allowed and op.target_warehouse_id not in allowed:
        raise not_found("Операцію")
    return op


# ---------- залишки і рухи ----------


def balances(db: Session, user: User, warehouse_id: int | None, q: str | None, low_only: bool) -> list[BalanceOut]:
    allowed = allowed_warehouses(db, user)
    stmt = select(StockBalance)
    if warehouse_id:
        if allowed is not None and warehouse_id not in allowed:
            return []
        stmt = stmt.where(StockBalance.warehouse_id == warehouse_id)
    elif allowed is not None:
        stmt = stmt.where(StockBalance.warehouse_id.in_(allowed or {-1}))
    rows = list(db.scalars(stmt))
    catalog = CatalogReader(db)
    whs = catalog.warehouses()
    prods = catalog.products({r.product_id for r in rows})
    out = []
    for r in rows:
        p = prods[r.product_id]
        if q and q.lower() not in p.name.lower() and q.lower() not in p.sku.lower():
            continue
        available = r.quantity - r.reserved
        low = domain.is_low(available, p.min_stock)
        if low_only and not low:
            continue
        out.append(
            BalanceOut(
                warehouse_id=r.warehouse_id,
                warehouse_name=whs[r.warehouse_id],
                product_id=p.id,
                sku=p.sku,
                name=p.name,
                category=p.category,
                unit=p.unit,
                quantity=r.quantity,
                reserved=r.reserved,
                available=available,
                min_stock=p.min_stock,
                low=low,
            )
        )
    out.sort(key=lambda b: (b.warehouse_name, b.name))
    return out


def movements(
    db: Session, user: User, product_id: int | None, warehouse_id: int | None, limit: int = 200
) -> list[MovementOut]:
    allowed = allowed_warehouses(db, user)
    q = select(StockMovement).order_by(StockMovement.id.desc()).limit(limit)
    if product_id:
        q = q.where(StockMovement.product_id == product_id)
    if warehouse_id:
        q = q.where(StockMovement.warehouse_id == warehouse_id)
    if allowed is not None:
        q = q.where(StockMovement.warehouse_id.in_(allowed or {-1}))
    rows = list(db.scalars(q))
    catalog = CatalogReader(db)
    whs = catalog.warehouses()
    prods = catalog.products({m.product_id for m in rows})
    return [
        MovementOut(
            id=m.id,
            created_at=m.created_at,
            kind=m.kind,
            warehouse_id=m.warehouse_id,
            warehouse_name=whs[m.warehouse_id],
            product_id=m.product_id,
            sku=prods[m.product_id].sku,
            delta=m.delta,
            quantity_after=m.quantity_after,
            operation_id=m.operation_id,
            reservation_id=m.reservation_id,
        )
        for m in rows
    ]


# ---------- резерви ----------


def create_reservation(db: Session, user: User, data: ReservationIn, idem_key: str | None) -> tuple[Reservation, bool]:
    if idem_key:
        existing = db.scalar(
            select(Reservation).where(Reservation.created_by == user.id, Reservation.idempotency_key == idem_key)
        )
        if existing:
            return existing, False
    catalog = CatalogReader(db)
    catalog.active_warehouse(data.warehouse_id)
    p = catalog.active_products({data.product_id})[data.product_id]
    try:
        domain.check_quantity(data.quantity, p.unit, p.sku)
        bal = repository.lock_balances(db, [(data.warehouse_id, data.product_id)])[(data.warehouse_id, data.product_id)]
        b = domain.Balance(bal.quantity, bal.reserved)
        domain.reserve(b, data.quantity, p.sku)
        bal.reserved = b.reserved
        r = Reservation(
            warehouse_id=data.warehouse_id,
            product_id=data.product_id,
            quantity=data.quantity,
            order_ref=data.order_ref,
            created_by=user.id,
            idempotency_key=idem_key,
        )
        db.add(r)
        db.commit()
    except domain.StockRuleError as e:
        db.rollback()
        raise _rule(e) from e
    return r, True


def _close(db: Session, user: User, res_id: int, action: str) -> Reservation:
    r = db.get(Reservation, res_id)
    if r is None:
        raise not_found("Резерв")
    if action == "ISSUE":
        require_warehouse(db, user, r.warehouse_id)
    if r.status != "ACTIVE":
        raise AppError(409, "RESERVATION_CLOSED", "Резерв уже закрито")
    bal = repository.lock_balances(db, [(r.warehouse_id, r.product_id)])[(r.warehouse_id, r.product_id)]
    db.refresh(r, with_for_update=True)
    if r.status != "ACTIVE":
        db.rollback()
        raise AppError(409, "RESERVATION_CLOSED", "Резерв уже закрито")
    b = domain.Balance(bal.quantity, bal.reserved)
    if action == "ISSUE":
        domain.issue_reserved(b, r.quantity)
        bal.quantity, bal.reserved = b.quantity, b.reserved
        _movement(db, "ISSUE", r.warehouse_id, r.product_id, -r.quantity, bal, reservation_id=r.id)
        r.status = "ISSUED"
    else:
        domain.release(b, r.quantity)
        bal.reserved = b.reserved
        r.status = "RELEASED"
    r.closed_by = user.id
    r.closed_at = datetime.now(UTC)
    db.commit()
    return r


def release_reservation(db: Session, user: User, res_id: int) -> Reservation:
    return _close(db, user, res_id, "RELEASE")


def issue_reservation(db: Session, user: User, res_id: int) -> Reservation:
    return _close(db, user, res_id, "ISSUE")


def list_reservations(db: Session, user: User, status: str | None) -> list[Reservation]:
    q = select(Reservation).order_by(Reservation.created_at.desc(), Reservation.id.desc()).limit(200)
    allowed = allowed_warehouses(db, user)
    if allowed is not None:
        q = q.where(Reservation.warehouse_id.in_(allowed or {-1}))
    if status:
        q = q.where(Reservation.status == status)
    return list(db.scalars(q))


def reservation_out(db: Session, r: Reservation, cache: dict | None = None) -> ReservationOut:
    catalog = CatalogReader(db)
    whs = catalog.warehouses()
    p = catalog.products({r.product_id})[r.product_id]
    out = ReservationOut.model_validate(r)
    out.warehouse_name, out.sku, out.product_name, out.unit = whs[r.warehouse_id], p.sku, p.name, p.unit
    return out
