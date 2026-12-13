import html
import json
import os
from datetime import datetime

from app import create_app, db
from app.products.models import Category, Product

CATEGORY_NAMES = {
    'electronics': 'Електроніка',
    'clothes': 'Одяг',
    'books': 'Книги',
    'home': 'Дім і сад',
    'other': 'Інше',
}

app = create_app()

with app.app_context():
    path = 'data/products.json'
    if not os.path.isfile(path):
        raise SystemExit('Файл data/products.json не знайдено, переносити нічого.')

    with open(path, encoding='utf-8') as f:
        rows = json.load(f).get('products', {}).values()

    imported = 0
    for row in rows:
        if db.session.scalar(db.select(Product).where(Product.name == row['name'])):
            continue   # вже перенесено

        cat_name = CATEGORY_NAMES.get(row.get('category'), 'Інше')
        category = db.session.scalar(db.select(Category).where(Category.name == cat_name))
        if category is None:
            category = Category(name=cat_name)
            db.session.add(category)
            db.session.flush()

        created = row.get('created_at')
        db.session.add(Product(
            name=row['name'],
            description='<p>' + html.escape(row.get('content', '')) + '</p>',
            price=float(row['price']),
            quantity=int(row.get('quantity', 0)),
            image=row.get('image'),
            category=category,
            created_at=datetime.fromisoformat(created) if created else datetime.utcnow(),
        ))
        imported += 1

    db.session.commit()
    print(f'Перенесено товарів: {imported}')