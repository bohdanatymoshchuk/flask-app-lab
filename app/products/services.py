from sqlalchemy import func, or_, select

from app import db
from app.products.models import Product
from app.shop.models import OrderItem

SORTS = {
    'new': Product.created_at.desc(),
    'price_asc': Product.price.asc(),
    'price_desc': Product.price.desc(),
    'name': Product.name.asc(),
}


def _search_condition(q):
    variants = {q, q.lower(), q.upper(), q.capitalize(), q.title()}
    conditions = []
    for variant in variants:
        conditions.append(Product.name.contains(variant, autoescape=True))
        conditions.append(Product.description.contains(variant, autoescape=True))
    return or_(*conditions)


def catalog_query(q='', category=None, sort='new', min_price=None, max_price=None, in_stock=False):
    stmt = select(Product).where(Product.is_active.is_(True))
    if q:
        stmt = stmt.where(_search_condition(q))
    if category:
        stmt = stmt.where(Product.category_id == category)
    if min_price is not None:
        stmt = stmt.where(Product.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)
    if in_stock:
        stmt = stmt.where(Product.quantity > 0)
    return stmt.order_by(SORTS.get(sort, SORTS['new']), Product.id.desc())


def get_related_products(product, limit=4):
    order_ids = select(OrderItem.order_id).where(OrderItem.product_id == product.id)
    result = list(db.session.scalars(
        select(Product)
        .join(OrderItem, OrderItem.product_id == Product.id)
        .where(OrderItem.order_id.in_(order_ids),
               Product.id != product.id,
               Product.is_active.is_(True))
        .group_by(Product.id)
        .order_by(func.count(OrderItem.id).desc())
        .limit(limit)
    ).all())

    if len(result) < limit and product.category_id:
        exclude = [product.id] + [p.id for p in result]
        result += db.session.scalars(
            select(Product)
            .where(Product.category_id == product.category_id,
                   Product.id.not_in(exclude),
                   Product.is_active.is_(True))
            .order_by(Product.created_at.desc(), Product.id.desc())
            .limit(limit - len(result))
        ).all()
    return result