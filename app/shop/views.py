from flask import Blueprint, flash, redirect, render_template, request, url_for

from app import db
from app.products.models import Product
from app.shop import cart as cart_service
from app.utils import csrf_protect

shop_bp = Blueprint('shop', __name__, template_folder='templates')


@shop_bp.route('/cart')
def view_cart():
    totals = cart_service.cart_totals()
    if totals['promo_error']:
        flash(totals['promo_error'], 'warning')
    return render_template('shop/cart.html', totals=totals, title='Кошик')


@shop_bp.route('/cart/update/<int:product_id>', methods=['POST'])
@csrf_protect
def update_cart(product_id):
    product = db.get_or_404(Product, product_id)
    qty = request.form.get('quantity', type=int, default=1)
    ok, message = cart_service.set_quantity(product, qty)
    flash(message, 'success' if ok else 'warning')
    return redirect(url_for('shop.view_cart'))


@shop_bp.route('/cart/remove/<int:product_id>', methods=['POST'])
@csrf_protect
def remove_item(product_id):
    cart_service.remove_from_cart(product_id)
    flash('Товар видалено з кошика.', 'info')
    return redirect(url_for('shop.view_cart'))


@shop_bp.route('/cart/clear', methods=['POST'])
@csrf_protect
def clear():
    cart_service.clear_cart()
    flash('Кошик очищено.', 'info')
    return redirect(url_for('shop.view_cart'))


@shop_bp.route('/cart/promo', methods=['POST'])
@csrf_protect
def apply_promo():
    ok, message = cart_service.apply_promo(request.form.get('code', ''))
    flash(message, 'success' if ok else 'warning')
    return redirect(url_for('shop.view_cart'))


@shop_bp.route('/cart/promo/remove', methods=['POST'])
@csrf_protect
def remove_promo():
    cart_service.remove_promo()
    flash('Промокод прибрано.', 'info')
    return redirect(url_for('shop.view_cart'))