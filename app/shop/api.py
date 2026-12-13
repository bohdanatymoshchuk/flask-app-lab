from flask import Blueprint, jsonify, request, url_for
from flask_login import current_user
from markupsafe import Markup

from app import db
from app.products.models import Product
from app.products.services import catalog_query
from app.shop.cart import add_to_cart, cart_count
from app.utils import csrf_protect

api_bp = Blueprint('api', __name__, url_prefix='/api')


def product_to_dict(product):
    return {
        'id': product.id,
        'name': product.name,
        'price': product.price,
        'quantity': product.quantity,
        'in_stock': product.in_stock,
        'category': product.category.name if product.category else None,
        'description': Markup(product.description).striptags(),
        'image_url': (url_for('products.static', filename=product.image)
                      if product.image else None),
    }

@api_bp.route('/cart/add/<int:product_id>', methods=['POST'])
@csrf_protect
def cart_add(product_id):
    product = db.get_or_404(Product, product_id)
    data = request.get_json(silent=True) or {}
    try:
        quantity = max(1, int(data.get('quantity', 1)))
    except (TypeError, ValueError):
        quantity = 1
    ok, message = add_to_cart(product, quantity)
    return jsonify(ok=ok, message=message, cart_count=cart_count()), (200 if ok else 409)

@api_bp.route('/wishlist/toggle/<int:product_id>', methods=['POST'])
@csrf_protect
def wishlist_toggle(product_id):
    if not current_user.is_authenticated:
        return jsonify(error='login_required',
                       message='Увійдіть, щоб користуватися списком бажань.',
                       login_url=url_for('users.login')), 401
    product = db.get_or_404(Product, product_id)
    if product in current_user.wishlist:
        current_user.wishlist.remove(product)
        active = False
    else:
        current_user.wishlist.append(product)
        active = True
    db.session.commit()
    return jsonify(active=active, count=len(current_user.wishlist))

@api_bp.route('/products')
def api_products():
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 9, type=int), 50)
    stmt = catalog_query(
        q=request.args.get('q', '').strip(),
        category=request.args.get('category', type=int),
        sort=request.args.get('sort', 'new'),
        min_price=request.args.get('min_price', type=float),
        max_price=request.args.get('max_price', type=float),
        in_stock=request.args.get('in_stock') == '1',
    )
    pagination = db.paginate(stmt, page=page, per_page=per_page, error_out=False)
    return jsonify(items=[product_to_dict(p) for p in pagination.items],
                   page=pagination.page, pages=pagination.pages, total=pagination.total)


@api_bp.route('/products/<int:product_id>')
def api_product(product_id):
    product = db.get_or_404(Product, product_id)
    if not product.is_active:
        return jsonify(error='not_found', message='Товар не знайдено.'), 404
    return jsonify(product_to_dict(product))