from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth.interfaces import User, current_user, require_roles
from app.modules.reports import service
from app.modules.reports.schemas import MovementRow, StockRow, Summary

router = APIRouter(prefix="/reports", tags=["reports"])
STOCK_COLS = {
    "warehouse": "Склад",
    "sku": "Артикул",
    "name": "Товар",
    "category": "Категорія",
    "unit": "Од.",
    "quantity": "Кількість",
    "reserved": "Резерв",
    "available": "Доступно",
    "min_stock": "Мінімум",
    "low": "Нижче мінімуму",
}
MOVE_COLS = {
    "warehouse": "Склад",
    "sku": "Артикул",
    "name": "Товар",
    "unit": "Од.",
    "incoming": "Надійшло",
    "outgoing": "Вибуло",
    "net": "Зміна",
}


def _csv(text: str, name: str) -> Response:
    return Response(
        text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}.csv"'},
    )


@router.get("/summary", response_model=Summary)
def summary(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return service.summary(db, user)


@router.get("/stock", response_model=list[StockRow])
def stock(
    warehouse_id: int | None = None,
    low_only: bool = False,
    format: str = "json",
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    rows = service.stock_report(db, user, warehouse_id, low_only)
    return _csv(service.to_csv(rows, STOCK_COLS), "stock") if format == "csv" else rows


@router.get("/movements", response_model=list[MovementRow])
def movements(
    date_from: date | None = None,
    date_to: date | None = None,
    warehouse_id: int | None = None,
    format: str = "json",
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("ADMIN", "MANAGER")),
):
    start, end = service.default_period()
    if date_from:
        start = datetime.combine(date_from, time(0)).astimezone()
    if date_to:
        end = datetime.combine(date_to + timedelta(days=1), time(0)).astimezone()
    rows = service.movement_report(db, user, start, end, warehouse_id)
    return _csv(service.to_csv(rows, MOVE_COLS), "movements") if format == "csv" else rows
