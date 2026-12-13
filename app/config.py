import os
import tempfile

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load_dotenv(os.path.join(BASE_DIR, '.env'))


class Config:
    """Базова конфігурація для всіх середовищ."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = os.environ.get('SQLALCHEMY_ECHO') == '1'

    PRODUCTS_DB_PATH = os.path.join(BASE_DIR, 'data', 'products.json')
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'app', 'products', 'static', 'uploads')
    MAX_IMAGE_SIZE = 2 * 1024 * 1024
    MAX_CONTENT_LENGTH = MAX_IMAGE_SIZE + 512 * 1024

    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'localhost')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 1025))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', '0') == '1'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME') or None
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD') or None
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'Shop <shop@localhost>')

    PRODUCTS_PER_PAGE = 9
    ORDERS_PER_PAGE = 10
    LOW_STOCK_THRESHOLD = 5
    CKEDITOR_PKG_TYPE = 'standard'


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///data.sqlite'


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    PRODUCTS_DB_PATH = os.path.join(tempfile.gettempdir(), 'test_products.json')
    BCRYPT_LOG_ROUNDS = 4
    MAIL_SUPPRESS_SEND = True


class ProductionConfig(Config):
    DEBUG = False
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///data.sqlite'


config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}
