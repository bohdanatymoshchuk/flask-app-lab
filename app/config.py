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

    # --- з лабораторної 5 (TinyDB + зображення товарів) ---
    PRODUCTS_DB_PATH = os.path.join(BASE_DIR, 'data', 'products.json')
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'app', 'products', 'static', 'uploads')
    MAX_IMAGE_SIZE = 2 * 1024 * 1024
    MAX_CONTENT_LENGTH = MAX_IMAGE_SIZE + 512 * 1024


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///data.sqlite'


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'      # окрема БД у пам'яті для тестів
    PRODUCTS_DB_PATH = os.path.join(tempfile.gettempdir(), 'test_products.json')


class ProductionConfig(Config):
    DEBUG = False
    SECRET_KEY = os.environ.get('SECRET_KEY')           # у production без запасного значення
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///data.sqlite'


config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}