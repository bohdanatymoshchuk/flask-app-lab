from flask import (Blueprint, abort, current_app, flash, redirect,
                   render_template, request, url_for)
from flask_login import current_user, login_required
from sqlalchemy import select

from app import db
from app.products.models import Product
from app.shop import cart as cart_service
from app.shop.forms import CheckoutForm
from app.shop.mail import send_order_confirmation, send_status_change
from app.shop.models import Order
from app.shop.services import StockError, create_order, restock_order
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

@shop_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    totals = cart_service.cart_totals()
    if not totals['items']:
        flash('Ваш кошик порожній.', 'info')
        return redirect(url_for('products.list_products'))

    form = CheckoutForm()
    if request.method == 'GET':
        form.full_name.data = current_user.username

    if form.validate_on_submit():
        try:
            order = create_order(current_user, form)
        except StockError as exc:
            flash(str(exc), 'danger')
            return redirect(url_for('shop.view_cart'))
        send_order_confirmation(order)
        flash(f'Замовлення №{order.id} оформлено! Лист із підтвердженням надіслано на {current_user.email}.', 'success')
        return redirect(url_for('shop.order_detail', order_id=order.id))

    return render_template('shop/checkout.html', form=form, totals=totals,
                           title='Оформлення замовлення')


@shop_bp.route('/orders')
@login_required
def order_history():
    page = request.args.get('page', 1, type=int)
    stmt = (select(Order).where(Order.user_id == current_user.id)
            .order_by(Order.created_at.desc(), Order.id.desc()))
    pagination = db.paginate(stmt, page=page,
                             per_page=current_app.config['ORDERS_PER_PAGE'],
                             error_out=False)
    return render_template('shop/orders.html', pagination=pagination, title='Мої замовлення')


@shop_bp.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    order = db.get_or_404(Order, order_id)
    if order.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    return render_template('shop/order_detail.html', order=order,
                           title=f'Замовлення №{order.id}')


@shop_bp.route('/orders/<int:order_id>/cancel', methods=['POST'])
@login_required
@csrf_protect
def cancel_order(order_id):
    order = db.get_or_404(Order, order_id)
    if order.user_id != current_user.id:
        abort(403)
    if order.status != 'new':
        flash('Це замовлення вже не можна скасувати.', 'warning')
    else:
        restock_order(order)
        order.status = 'cancelled'
        db.session.commit()
        current_app.logger.info('Замовлення №%s скасовано користувачем %s', order.id, current_user.email)
        send_status_change(order)
        flash('Замовлення скасовано, товари повернено на склад.', 'info')
    return redirect(url_for('shop.order_detail', order_id=order.id))

@shop_bp.route('/wishlist')
@login_required
def wishlist():
    products = sorted(current_user.wishlist, key=lambda p: p.id, reverse=True)
    return render_template('shop/wishlist.html', products=products, title='Список бажань')