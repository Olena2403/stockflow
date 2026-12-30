from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth.interfaces import User, current_user, require_roles
from app.modules.inventory import service
from app.modules.inventory.schemas import (
    BalanceOut,
    MovementOut,
    OperationIn,
    OperationOut,
    ReservationIn,
    ReservationOut,
)

router = APIRouter(tags=["inventory"])
operators = require_roles("ADMIN", "STOREKEEPER")
sales = require_roles("ADMIN", "MANAGER")


@router.get("/stock", response_model=list[BalanceOut])
def stock(
    warehouse_id: int | None = None,
    q: str | None = None,
    low_only: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.balances(db, user, warehouse_id, q, low_only)


@router.get("/movements", response_model=list[MovementOut])
def movements(
    product_id: int | None = None,
    warehouse_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.movements(db, user, product_id, warehouse_id)


@router.post("/operations", response_model=OperationOut, status_code=201)
def create_operation(
    body: OperationIn,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(operators),
    idempotency_key: str | None = Header(default=None, max_length=64),
):
    """Проводить документ надходження, списання або переміщення.

    Заголовок Idempotency-Key захищає від подвійного проведення при повторному запиті."""
    op, created = service.create_operation(db, user, body, idempotency_key)
    if not created:
        response.status_code = 200
    return service.operation_out(db, op)


@router.get("/operations", response_model=list[OperationOut])
def list_operations(
    warehouse_id: int | None = None,
    type: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return [service.operation_out(db, op) for op in service.list_operations(db, user, warehouse_id, type)]


@router.get("/operations/{operation_id}", response_model=OperationOut)
def get_operation(operation_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return service.operation_out(db, service.get_operation(db, user, operation_id))


@router.post("/reservations", response_model=ReservationOut, status_code=201)
def create_reservation(
    body: ReservationIn,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(sales),
    idempotency_key: str | None = Header(default=None, max_length=64),
):
    r, created = service.create_reservation(db, user, body, idempotency_key)
    if not created:
        response.status_code = 200
    return service.reservation_out(db, r)


@router.get("/reservations", response_model=list[ReservationOut])
def list_reservations(status: str | None = None, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return [service.reservation_out(db, r) for r in service.list_reservations(db, user, status)]


@router.post("/reservations/{reservation_id}/release", response_model=ReservationOut)
def release(reservation_id: int, db: Session = Depends(get_db), user: User = Depends(sales)):
    return service.reservation_out(db, service.release_reservation(db, user, reservation_id))


@router.post("/reservations/{reservation_id}/issue", response_model=ReservationOut)
def issue(reservation_id: int, db: Session = Depends(get_db), user: User = Depends(operators)):
    return service.reservation_out(db, service.issue_reservation(db, user, reservation_id))
