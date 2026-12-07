import os

from flask import Flask, render_template, redirect, url_for, flash, request
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase
from flask_bcrypt import Bcrypt
from flask_login import LoginManager

from app.config import config

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        "ix": 'ix_%(column_0_label)s',
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s"
    })


db = SQLAlchemy(model_class=Base)
migrate = Migrate()
bcrypt = Bcrypt()
login_manager = LoginManager()

def create_app(config_name=None):
    config_name = config_name or os.environ.get('FLASK_CONFIG', 'development')

    app = Flask(__name__)
    app.config.from_object(config[config_name])

    if config_name == 'production' and not app.config.get('SECRET_KEY'):
        raise RuntimeError('У production потрібно задати SECRET_KEY у змінних середовища.')

    db.init_app(app)
    migrate.init_app(app, db, render_as_batch=True)
    bcrypt.init_app(app)

    login_manager.init_app(app)

    login_manager.login_view = 'users.login'
    login_manager.login_message = 'Будь ласка, увійдіть, щоб отримати доступ до цієї сторінки.'
    login_manager.login_message_category = 'warning'

    from app.views import main_bp
    from app.users.views import users_bp
    from app.products.views import products_bp
    from app.posts import post_bp
    from app.products import storage
    from app.users import models as users_models  # noqa: F401

    app.register_blueprint(main_bp)
    app.register_blueprint(users_bp, url_prefix='/users')
    app.register_blueprint(products_bp)
    app.register_blueprint(post_bp, url_prefix='/post')

    with app.app_context():
        storage.init_storage()

    @app.errorhandler(404)
    def not_found(e):
        return render_template('404.html'), 404

    @app.errorhandler(413)
    def too_large(e):
        flash('Файл завеликий. Максимальний розмір зображення — 2 МБ.', 'danger')
        return redirect(request.referrer or url_for('products.list_products'))

    return app