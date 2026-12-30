from decimal import Decimal

from app.modules.inventory import service
from app.modules.inventory.schemas import LineIn, OperationIn, ReservationIn

# Початкові залишки: (склад, артикул) -> кількість
START = {
    0: {
        "EL-001": 1500,
        "EL-002": 120,
        "EL-003": 35,
        "BM-001": 300,
        "BM-002": 80,
        "BM-003": 140,
        "TL-001": 12,
        "TL-002": 25,
        "PT-001": 40,
        "PT-002": 10,
    },
    1: {"EL-001": 400, "EL-002": 20, "BM-001": 90, "BM-003": 45, "PT-001": 18},
    2: {"EL-002": 60, "BM-001": 30, "TL-001": 3},
}


def seed(db, ctx: dict) -> None:
    whs, prods = ctx["warehouses"], {p.sku: p for p in ctx["products"]}
    admin, manager, keeper = ctx["admin"], ctx["manager"], ctx["keeper"]
    for i, items in START.items():
        lines = [LineIn(product_id=prods[s].id, quantity=Decimal(q)) for s, q in items.items()]
        service.create_operation(
            db,
            admin,
            OperationIn(type="RECEIPT", warehouse_id=whs[i].id, document_no=f"ПН-{100 + i}", lines=lines),
            None,
        )
    service.create_operation(
        db,
        keeper,
        OperationIn(
            type="TRANSFER",
            warehouse_id=whs[0].id,
            target_warehouse_id=whs[1].id,
            document_no="ПМ-1",
            lines=[LineIn(product_id=prods["EL-003"].id, quantity=Decimal(10))],
        ),
        None,
    )
    service.create_operation(
        db,
        keeper,
        OperationIn(
            type="WRITE_OFF",
            warehouse_id=whs[0].id,
            reason="Пошкоджено під час розвантаження",
            lines=[LineIn(product_id=prods["BM-002"].id, quantity=Decimal(3))],
        ),
        None,
    )
    service.create_reservation(
        db,
        manager,
        ReservationIn(
            warehouse_id=whs[0].id, product_id=prods["TL-001"].id, quantity=Decimal(4), order_ref="ЗМ-2026-015"
        ),
        None,
    )
