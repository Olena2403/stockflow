import csv
import io
from datetime import UTC, datetime, time, timedelta

from sqlalchemy.orm import Session

from app.modules.auth.interfaces import User, allowed_warehouses
from app.modules.catalog.interfaces import CatalogReader
from app.modules.inventory.interfaces import StockReader
from app.modules.reports.schemas import MovementRow, StockRow, Summary


def _scope(db: Session, user: User, warehouse_id: int | None) -> set[int] | None:
    allowed = allowed_warehouses(db, user)
    if warehouse_id:
        return {warehouse_id} if allowed is None or warehouse_id in allowed else set()
    return allowed


def stock_report(db: Session, user: User, warehouse_id: int | None, low_only: bool = False) -> list[StockRow]:
    catalog, stock = CatalogReader(db), StockReader(db)
    whs, prods = catalog.warehouses(), catalog.products()
    rows = []
    for b in stock.balances(_scope(db, user, warehouse_id)):
        p = prods[b.product_id]
        available = b.quantity - b.reserved
        low = p.min_stock > 0 and available < p.min_stock
        if low_only and not low:
            continue
        rows.append(
            StockRow(
                warehouse=whs[b.warehouse_id],
                sku=p.sku,
                name=p.name,
                category=p.category,
                unit=p.unit,
                quantity=b.quantity,
                reserved=b.reserved,
                available=available,
                min_stock=p.min_stock,
                low=low,
            )
        )
    rows.sort(key=lambda r: (r.warehouse, r.name))
    return rows


def movement_report(
    db: Session, user: User, date_from: datetime, date_to: datetime, warehouse_id: int | None
) -> list[MovementRow]:
    catalog = CatalogReader(db)
    whs, prods = catalog.warehouses(), catalog.products()
    rows = [
        MovementRow(
            warehouse=whs[t.warehouse_id],
            sku=prods[t.product_id].sku,
            name=prods[t.product_id].name,
            unit=prods[t.product_id].unit,
            incoming=t.incoming,
            outgoing=t.outgoing,
            net=t.incoming - t.outgoing,
        )
        for t in StockReader(db).movement_totals(date_from, date_to, _scope(db, user, warehouse_id))
    ]
    rows.sort(key=lambda r: (r.warehouse, r.name))
    return rows


def summary(db: Session, user: User) -> Summary:
    catalog, stock = CatalogReader(db), StockReader(db)
    today = datetime.combine(datetime.now(UTC).date(), time(0), tzinfo=UTC)
    scope = allowed_warehouses(db, user)
    return Summary(
        products=len(catalog.products()),
        warehouses=len(catalog.warehouses()) if scope is None else len(scope),
        low_stock=len(stock_report(db, user, None, low_only=True)),
        operations_today=stock.operations_since(today),
        active_reservations=stock.active_reservations(),
    )


def to_csv(rows: list, columns: dict[str, str]) -> str:
    """CSV з крапкою з комою і BOM – так його правильно відкриває Excel з українською мовою."""
    buf = io.StringIO()
    buf.write("\ufeff")
    w = csv.writer(buf, delimiter=";")
    w.writerow(columns.values())
    for r in rows:
        d = r.model_dump()
        w.writerow(
            [
                str(d[k]).replace(".", ",")
                if not isinstance(d[k], str | bool)
                else ("так" if d[k] is True else "" if d[k] is False else d[k])
                for k in columns
            ]
        )
    return buf.getvalue()


def default_period() -> tuple[datetime, datetime]:
    end = datetime.now(UTC) + timedelta(seconds=1)
    return end - timedelta(days=30), end
