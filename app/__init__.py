import os
import logging 

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_bcrypt import Bcrypt
from flask_ckeditor import CKEditor
from flask_login import LoginManager
from flask_mail import Mail
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import generate_csrf
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase
from logging.handlers import RotatingFileHandler

from app.config import config

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        'ix': 'ix_%(column_0_label)s',
        'uq': 'uq_%(table_name)s_%(column_0_name)s',
        'ck': 'ck_%(table_name)s_%(constraint_name)s',
        'fk': 'fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s',
        'pk': 'pk_%(table_name)s',
    })


db = SQLAlchemy(model_class=Base)
migrate = Migrate()
bcrypt = Bcrypt()
login_manager = LoginManager()
mail = Mail()
ckeditor = CKEditor()

def configure_logging(app):
    if app.testing:
        return
    os.makedirs('logs', exist_ok=True)
    handler = RotatingFileHandler('logs/shop.log', maxBytes=1_000_000,
                                  backupCount=3, encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
    handler.setLevel(logging.INFO)
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)

def create_app(config_name=None):
    config_name = config_name or os.environ.get('FLASK_CONFIG', 'development')

    app = Flask(__name__)
    app.config.from_object(config[config_name])
    configure_logging(app)

    if config_name == 'production' and not app.config.get('SECRET_KEY'):
        raise RuntimeError('У production потрібно задати SECRET_KEY у змінних середовища.')

    db.init_app(app)
    migrate.init_app(app, db, render_as_batch=True)
    bcrypt.init_app(app)
    mail.init_app(app)
    ckeditor.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'users.login'
    login_manager.login_message = 'Будь ласка, увійдіть, щоб отримати доступ до цієї сторінки.'
    login_manager.login_message_category = 'warning'

    from app.users import models as users_models
    from app.products import models as products_models
    from app.shop import models as shop_models

    from app.views import main_bp
    from app.users.views import users_bp
    from app.products.views import products_bp
    from app.shop.views import shop_bp
    from app.shop.api import api_bp
    from app.posts import post_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(users_bp, url_prefix='/users')
    app.register_blueprint(products_bp)
    app.register_blueprint(shop_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(post_bp, url_prefix='/post')

    from app.admin_panel import init_admin
    init_admin(app)

    app.jinja_env.globals['csrf_token'] = generate_csrf

    @app.context_processor
    def inject_shop_globals():
        from app.shop.cart import cart_count
        return {'cart_count': cart_count()}

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('403.html', title='Доступ заборонено'), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('404.html'), 404

    @app.errorhandler(413)
    def too_large(e):
        flash('Файл завеликий. Максимальний розмір зображення — 2 МБ.', 'danger')
        return redirect(request.referrer or url_for('products.list_products'))

    return app