from flask import session
from sqlalchemy import select

from app import db
from app.products.models import Product
from app.shop.models import PromoCode

CART_KEY = 'cart'
PROMO_KEY = 'promo_code'


def cart_count():
    return sum(session.get(CART_KEY, {}).values())


def add_to_cart(product, qty=1):
    # додає товар з урахуванням залишків; повертає (успіх, повідомлення)
    if not product.is_active:
        return False, 'Цей товар недоступний.'
    if product.quantity <= 0:
        return False, 'Товару немає в наявності.'
    cart = dict(session.get(CART_KEY, {}))
    new_qty = cart.get(str(product.id), 0) + qty
    if new_qty > product.quantity:
        return False, f'Доступно лише {product.quantity} шт.'
    cart[str(product.id)] = new_qty
    session[CART_KEY] = cart
    return True, 'Товар додано до кошика.'


def set_quantity(product, qty):
    cart = dict(session.get(CART_KEY, {}))
    if qty <= 0:
        cart.pop(str(product.id), None)
        session[CART_KEY] = cart
        return True, 'Товар видалено з кошика.'
    if qty > product.quantity:
        return False, f'Доступно лише {product.quantity} шт.'
    cart[str(product.id)] = qty
    session[CART_KEY] = cart
    return True, 'Кількість оновлено.'


def remove_from_cart(product_id):
    cart = dict(session.get(CART_KEY, {}))
    cart.pop(str(product_id), None)
    session[CART_KEY] = cart


def clear_cart():
    session.pop(CART_KEY, None)
    session.pop(PROMO_KEY, None)


def get_cart_items():
    cart = session.get(CART_KEY, {})
    if not cart:
        return []
    ids = [int(pid) for pid in cart]
    products = {p.id: p for p in db.session.scalars(select(Product).where(Product.id.in_(ids)))}
    items = []
    for pid, qty in cart.items():
        product = products.get(int(pid))
        if product is None or not product.is_active:
            continue   # товар видалено або прихований
        items.append({
            'product': product,
            'quantity': qty,
            'line_total': round(product.price * qty, 2),
            'enough': product.quantity >= qty,
        })
    return items


def get_promo(code):
    if not code:
        return None
    return db.session.scalar(select(PromoCode).where(PromoCode.code == code.strip().upper()))


def apply_promo(code):
    promo = get_promo(code)
    if promo is None:
        return False, 'Такого промокоду не існує.'
    subtotal = round(sum(i['line_total'] for i in get_cart_items()), 2)
    error = promo.validate(subtotal)
    if error:
        return False, error
    session[PROMO_KEY] = promo.code
    return True, f'Промокод {promo.code} застосовано.'


def remove_promo():
    session.pop(PROMO_KEY, None)


def cart_totals():
    items = get_cart_items()
    subtotal = round(sum(i['line_total'] for i in items), 2)

    promo, promo_error = None, None
    code = session.get(PROMO_KEY)
    if code:
        promo = get_promo(code)
        promo_error = promo.validate(subtotal) if promo else 'Промокод не знайдено.'
        if promo_error:
            session.pop(PROMO_KEY, None) 
            promo = None

    discount = promo.discount_for(subtotal) if promo else 0.0
    return {
        'items': items,
        'subtotal': subtotal,
        'promo': promo,
        'promo_error': promo_error,
        'discount': discount,
        'total': round(subtotal - discount, 2),
        'all_enough': all(i['enough'] for i in items),
    }