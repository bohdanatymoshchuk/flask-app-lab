from flask import Blueprint, jsonify, request

from app import db
from app.products.models import Product
from app.shop.cart import add_to_cart, cart_count
from app.utils import csrf_protect

api_bp = Blueprint('api', __name__, url_prefix='/api')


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