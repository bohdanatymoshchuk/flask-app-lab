from flask import abort, redirect, request, url_for
from flask_admin import Admin, AdminIndexView
from flask_admin.contrib.sqla import ModelView
from flask_admin.form import SecureForm
from flask_login import current_user
from sqlalchemy import inspect as sa_inspect
from wtforms import ValidationError
from wtforms import FloatField, ValidationError

from app import db
from app.products.models import Category
from app.shop.mail import send_status_change
from app.shop.models import ORDER_STATUSES, Order, PromoCode
from app.shop.services import restock_order
from app.users.models import User


class AdminAccessMixin:
    def is_accessible(self):
        return current_user.is_authenticated and current_user.is_admin

    def inaccessible_callback(self, name, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('users.login', next=request.url))
        abort(403)


class SecureIndexView(AdminAccessMixin, AdminIndexView):
    pass


class SecureModelView(AdminAccessMixin, ModelView):
    page_size = 20


class CategoryAdmin(SecureModelView):
    column_list = ('id', 'name')
    form_columns = ('name',)
    column_searchable_list = ('name',)


class PromoCodeAdmin(SecureModelView):
    column_list = ('code', 'discount_type', 'value', 'min_order_total',
                   'max_uses', 'used_count', 'valid_until', 'is_active')
    column_searchable_list = ('code',)
    form_columns = ('code', 'discount_type', 'value', 'min_order_total',
                    'max_uses', 'valid_from', 'valid_until', 'is_active')
    form_overrides = {
        'value': FloatField,
        'min_order_total': FloatField,
    }
    form_choices = {'discount_type': [('percent', 'Відсоток (%)'),
                                      ('fixed', 'Фіксована сума (грн)')]}

    def on_model_change(self, form, model, is_created):
        model.code = model.code.strip().upper()
        if model.value is None or model.value <= 0:
            raise ValidationError('Значення знижки має бути додатним.')
        if model.discount_type == 'percent' and model.value > 100:
            raise ValidationError('Відсоток знижки не може перевищувати 100.')


class OrderAdmin(SecureModelView):
    can_create = False
    can_delete = False
    can_view_details = True
    column_list = ('id', 'user', 'status', 'subtotal', 'discount', 'total', 'created_at')
    column_details_list = ('id', 'user', 'status', 'full_name', 'phone', 'address', 'comment',
                           'subtotal', 'discount', 'total', 'promo_code', 'created_at', 'items')
    column_default_sort = ('created_at', True)
    column_filters = ('status', 'created_at')
    column_searchable_list = ('full_name', 'phone')
    form_columns = ('status',)
    form_choices = {'status': list(ORDER_STATUSES.items())}

    def on_model_change(self, form, model, is_created):
        history = sa_inspect(model).attrs.status.history
        old = history.deleted[0] if history.deleted else None
        model._old_status = old
        if old == 'cancelled' and model.status != 'cancelled':
            raise ValidationError('Скасоване замовлення не можна відновити.')
        if old and old != 'cancelled' and model.status == 'cancelled':
            restock_order(model)

    def after_model_change(self, form, model, is_created):
        old = getattr(model, '_old_status', None)
        if old and old != model.status:
            send_status_change(model)


class UserAdmin(SecureModelView):
    can_create = False
    can_delete = False
    column_list = ('id', 'username', 'email', 'role')
    column_searchable_list = ('username', 'email')
    form_columns = ('username', 'email', 'role')
    form_choices = {'role': [('customer', 'Покупець'), ('admin', 'Адміністратор')]}


def init_admin(app):
    admin = Admin(app, name='Магазин: адмін-панель',
                  index_view=SecureIndexView(url='/admin'))
    admin.add_view(CategoryAdmin(Category, db.session, name='Категорії'))
    admin.add_view(OrderAdmin(Order, db.session, name='Замовлення'))
    admin.add_view(PromoCodeAdmin(PromoCode, db.session, name='Промокоди'))
    admin.add_view(UserAdmin(User, db.session, name='Користувачі'))