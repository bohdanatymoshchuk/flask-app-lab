from flask import (Blueprint, abort, current_app, flash, redirect,
                   render_template, request, url_for)
from flask_login import current_user
from sqlalchemy import func, select

from app import db
from app.products.forms import DeleteForm, ProductForm
from app.products.models import Category, Product
from app.products.services import catalog_query, get_related_products
from app.shop.models import OrderItem
from app.utils import (admin_required, delete_image, has_upload,
                       sanitize_html, save_image)

products_bp = Blueprint('products', __name__, template_folder='templates',
                        static_folder='static', url_prefix='/product')


def _wished_ids():
    if current_user.is_authenticated:
        return {p.id for p in current_user.wishlist}
    return set()


@products_bp.route('/', strict_slashes=False)
def list_products():
    page = request.args.get('page', 1, type=int)
    filters = {
        'q': request.args.get('q', '').strip(),
        'category': request.args.get('category', type=int),
        'sort': request.args.get('sort', 'new'),
        'min_price': request.args.get('min_price', type=float),
        'max_price': request.args.get('max_price', type=float),
        'in_stock': request.args.get('in_stock') == '1',
    }
    pagination = db.paginate(catalog_query(**filters), page=page,
                             per_page=current_app.config['PRODUCTS_PER_PAGE'],
                             error_out=False)
    categories = db.session.scalars(select(Category).order_by(Category.name)).all()
    return render_template('products/catalog.html', pagination=pagination,
                           categories=categories, filters=filters,
                           wished_ids=_wished_ids(), title='Каталог')


@products_bp.route('/<int:product_id>')
def detail_product(product_id):
    product = db.get_or_404(Product, product_id)
    is_admin = current_user.is_authenticated and current_user.is_admin
    if not product.is_active and not is_admin:
        abort(404)
    return render_template('products/detail.html', product=product,
                           related=get_related_products(product),
                           wished_ids=_wished_ids(), delete_form=DeleteForm(),
                           title=product.name)


@products_bp.route('/manage')
@admin_required
def manage_products():
    products = db.session.scalars(select(Product).order_by(Product.id.desc())).all()
    return render_template('products/manage.html', products=products,
                           delete_form=DeleteForm(), title='Керування товарами')


def _apply_form(product, form):
    product.name = form.name.data
    product.description = sanitize_html(form.description.data)
    product.price = round(float(form.price.data), 2)
    product.quantity = form.quantity.data
    product.is_active = form.is_active.data
    product.category_id = form.category.data or None


@products_bp.route('/add', methods=['GET', 'POST'])
@admin_required
def add_product():
    form = ProductForm()
    if form.validate_on_submit():
        product = Product()
        _apply_form(product, form)
        if has_upload(form.image):
            product.image = save_image(form.image.data)
        db.session.add(product)
        db.session.commit()
        flash('Товар додано.', 'success')
        return redirect(url_for('products.detail_product', product_id=product.id))
    return render_template('products/product_form.html', form=form, product=None,
                           title='Новий товар')


@products_bp.route('/<int:product_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_product(product_id):
    product = db.get_or_404(Product, product_id)
    form = ProductForm(obj=product)
    if request.method == 'GET':
        form.category.data = product.category_id or 0
    if form.validate_on_submit():
        _apply_form(product, form)
        if has_upload(form.image):
            new_path = save_image(form.image.data)
            delete_image(product.image)
            product.image = new_path
        db.session.commit()
        flash('Зміни збережено.', 'success')
        return redirect(url_for('products.detail_product', product_id=product.id))
    return render_template('products/product_form.html', form=form, product=product,
                           title='Редагування товару')


@products_bp.route('/<int:product_id>/delete', methods=['POST'])
@admin_required
def delete_product(product_id):
    if not DeleteForm().validate_on_submit():
        abort(400)
    product = db.get_or_404(Product, product_id)
    used = db.session.scalar(select(func.count(OrderItem.id))
                             .where(OrderItem.product_id == product.id))
    if used:
        product.is_active = False
        db.session.commit()
        flash('Товар є в замовленнях, тому його приховано з каталогу (архівовано).', 'info')
    else:
        product.wished_by.clear()
        delete_image(product.image)
        db.session.delete(product)
        db.session.commit()
        flash('Товар видалено.', 'success')
    return redirect(url_for('products.manage_products'))