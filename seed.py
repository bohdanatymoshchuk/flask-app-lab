from datetime import datetime, timedelta

from app import create_app, db
from app.products.models import Category, Product
from app.shop.models import PromoCode
from app.users.models import User

DATA = {
    'Ноутбуки': [
        ('Ноутбук Lenovo IdeaPad 3', 24999.0, 7),
        ('Ноутбук ASUS VivoBook 15', 27999.0, 3),
        ('Ноутбук HP 250 G9', 21999.0, 0),
        ('Ноутбук Acer Aspire 5', 23999.0, 12),
    ],
    'Смартфони': [
        ('Смартфон Samsung Galaxy A54', 15999.0, 20),
        ('Смартфон Xiaomi Redmi Note 12', 9999.0, 4),
        ('Смартфон Apple iPhone 13', 28999.0, 2),
        ('Смартфон Motorola Moto G73', 8999.0, 15),
    ],
    'Аксесуари': [
        ('Бездротова миша Logitech M185', 499.0, 50),
        ('Клавіатура Logitech K380', 1299.0, 9),
        ('Навушники JBL Tune 510BT', 1599.0, 6),
        ('Зарядний пристрій Anker 20W', 599.0, 30),
    ],
}

app = create_app()

with app.app_context():
    for cat_name, items in DATA.items():
        category = db.session.scalar(db.select(Category).where(Category.name == cat_name))
        if category is None:
            category = Category(name=cat_name)
            db.session.add(category)
        for name, price, qty in items:
            if db.session.scalar(db.select(Product).where(Product.name == name)):
                continue
            db.session.add(Product(
                name=name,
                description=f'<p>Опис товару <strong>{name}</strong>.</p>'
                            '<ul><li>Гарантія 12 місяців</li><li>Швидка доставка</li></ul>',
                price=price, quantity=qty, category=category,
            ))

    promos = [
        PromoCode(code='WELCOME10', discount_type='percent', value=10),
        PromoCode(code='MINUS500', discount_type='fixed', value=500,
                  min_order_total=3000, max_uses=50),
        PromoCode(code='EXPIRED', discount_type='percent', value=20,
                  valid_until=datetime.utcnow() - timedelta(days=1)),
    ]
    for promo in promos:
        if not db.session.scalar(db.select(PromoCode).where(PromoCode.code == promo.code)):
            db.session.add(promo)

    if not db.session.scalar(db.select(User).where(User.email == 'admin@shop.com')):
        db.session.add(User(username='admin', email='admin@shop.com',
                            password=User.hash_password('Admin123!'), role='admin'))

    db.session.commit()
    print('Демо-дані додано. Адміністратор: admin@shop.com / Admin123!')