from app.modules.auth.models import User, UserWarehouse


def seed(db, ctx: dict) -> None:
    pw = ctx["password_hash"]
    admin = User(email="admin@test.ua", full_name="Адміністратор системи", password_hash=pw, role="ADMIN")
    manager = User(email="manager@test.ua", full_name="Ірина Савчук", password_hash=pw, role="MANAGER")
    keeper = User(email="keeper@test.ua", full_name="Петро Олійник", password_hash=pw, role="STOREKEEPER")
    keeper2 = User(email="keeper2@test.ua", full_name="Марія Гнатюк", password_hash=pw, role="STOREKEEPER")
    db.add_all([admin, manager, keeper, keeper2])
    db.flush()
    main, north = ctx["warehouses"][0], ctx["warehouses"][1]
    db.add_all(
        [
            UserWarehouse(user_id=keeper.id, warehouse_id=main.id),
            UserWarehouse(user_id=keeper2.id, warehouse_id=north.id),
        ]
    )
    ctx.update(admin=admin, manager=manager, keeper=keeper, keeper2=keeper2)
