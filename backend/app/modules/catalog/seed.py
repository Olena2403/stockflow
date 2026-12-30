from decimal import Decimal

from app.modules.catalog.models import Category, Product, Warehouse

PRODUCTS = [
    ("EL-001", "Кабель ВВГ 3×2,5", "Електротовари", "m", 200),
    ("EL-002", "Автоматичний вимикач 16 А", "Електротовари", "pcs", 30),
    ("EL-003", "Розетка подвійна", "Електротовари", "pcs", 40),
    ("BM-001", "Цемент М500, 25 кг", "Будматеріали", "pack", 50),
    ("BM-002", "Шпаклівка фінішна, 20 кг", "Будматеріали", "pack", 20),
    ("BM-003", "Гіпсокартон 12,5 мм", "Будматеріали", "pcs", 60),
    ("TL-001", "Шуруповерт акумуляторний", "Інструменти", "pcs", 5),
    ("TL-002", "Набір свердел 10 шт.", "Інструменти", "pack", 10),
    ("PT-001", "Фарба інтер'єрна біла, 10 л", "Фарби", "pcs", 15),
    ("PT-002", "Ґрунтовка глибокопроникна, 5 л", "Фарби", "pcs", 15),
]


def seed(db, ctx: dict) -> None:
    whs = [
        Warehouse(code="KY-MAIN", name="Центральний склад", address="Київ, вул. Складська, 1"),
        Warehouse(code="LV-01", name="Склад Львів", address="Львів, вул. Городоцька, 200"),
        Warehouse(code="DN-01", name="Склад Дніпро", address="Дніпро, просп. Слобожанський, 10"),
    ]
    db.add_all(whs)
    cats = {n: Category(name=n) for n in sorted({p[2] for p in PRODUCTS})}
    db.add_all(cats.values())
    db.flush()
    products = [
        Product(sku=s, name=n, category_id=cats[c].id, unit=u, min_stock=Decimal(m)) for s, n, c, u, m in PRODUCTS
    ]
    db.add_all(products)
    db.flush()
    ctx.update(warehouses=whs, products=products)
