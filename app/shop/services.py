from flask import current_app
from sqlalchemy import or_, update

from app import db
from app.products.models import Product
from app.shop.cart import cart_totals, clear_cart
from app.shop.models import Order, OrderItem, PromoCode


class StockError(Exception):
    pass


def create_order(user, form):
    totals = cart_totals()
    items = totals['items']
    if not items:
        raise StockError('Кошик порожній.')

    for item in items:
        if not item['enough']:
            name = item['product'].name
            raise StockError(f'Недостатньо товару «{name}»: доступно {item["product"].quantity} шт.')

    promo = totals['promo']
    order = Order(
        user_id=user.id,
        status='new',
        subtotal=totals['subtotal'],
        discount=totals['discount'],
        total=totals['total'],
        promo_code_id=promo.id if promo else None,
        full_name=form.full_name.data,
        phone=form.phone.data,
        address=form.address.data,
        comment=form.comment.data or None,
    )

    try:
        for item in items:
            product, qty = item['product'], item['quantity']
            result = db.session.execute(
                update(Product)
                .where(Product.id == product.id, Product.quantity >= qty)
                .values(quantity=Product.quantity - qty)
            )
            if result.rowcount == 0:
                raise StockError(f'Товар «{product.name}» щойно закінчився.')
            order.items.append(OrderItem(
                product_id=product.id,
                product_name=product.name,
                unit_price=product.price,
                quantity=qty,
            ))

        if promo:
            result = db.session.execute(
                update(PromoCode)
                .where(PromoCode.id == promo.id,
                       or_(PromoCode.max_uses.is_(None),
                           PromoCode.used_count < PromoCode.max_uses))
                .values(used_count=PromoCode.used_count + 1)
            )
            if result.rowcount == 0:
                raise StockError('Ліміт використань промокоду вичерпано.')

        db.session.add(order)
        db.session.commit()
        current_app.logger.info('Замовлення №%s оформлено: %s, сума %.2f грн', order.id, user.email, order.total)
    except StockError:
        db.session.rollback()
        raise

    clear_cart()
    return order


def restock_order(order):
    for item in order.items:
        if item.product_id:
            db.session.execute(
                update(Product)
                .where(Product.id == item.product_id)
                .values(quantity=Product.quantity + item.quantity)
            )
    if order.promo_code_id:
        db.session.execute(
            update(PromoCode)
            .where(PromoCode.id == order.promo_code_id, PromoCode.used_count > 0)
            .values(used_count=PromoCode.used_count - 1)
        )