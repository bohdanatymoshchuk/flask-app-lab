from decimal import Decimal

from flask import current_app
from flask_ckeditor import CKEditorField
from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from PIL import Image
from wtforms import (BooleanField, DecimalField, IntegerField, SelectField,
                     StringField, SubmitField)
from wtforms.validators import (DataRequired, InputRequired, Length, NumberRange,
                                Optional, ValidationError)

from app import db
from app.products.models import Category


def two_decimal_places(form, field):
    if field.data is None:
        return
    exp = field.data.as_tuple().exponent
    if isinstance(exp, int) and exp < -2:
        raise ValidationError('Ціна може мати не більше двох знаків після коми.')


def max_image_size(form, field):
    f = field.data
    if f is None or not getattr(f, 'filename', ''):
        return
    f.stream.seek(0, 2)
    size = f.stream.tell()
    f.stream.seek(0)
    limit = current_app.config['MAX_IMAGE_SIZE']
    if size > limit:
        raise ValidationError(f'Файл завеликий (максимум {limit // 1024} КБ).')


def is_real_image(form, field):
    f = field.data
    if f is None or not getattr(f, 'filename', ''):
        return
    try:
        Image.open(f.stream).verify()
    except Exception:
        raise ValidationError('Файл не є коректним зображенням.')
    finally:
        f.stream.seek(0)


class ProductForm(FlaskForm):
    name = StringField('Назва', validators=[
        DataRequired(message='Вкажіть назву товару.'),
        Length(min=3, max=100, message='Назва має містити від 3 до 100 символів.'),
    ])
    description = CKEditorField('Опис', validators=[
        DataRequired(message='Додайте опис товару.'),
    ])
    price = DecimalField('Ціна, грн', places=2, validators=[
        InputRequired(message='Вкажіть ціну.'),
        NumberRange(min=Decimal('0.01'), message='Ціна має бути додатною.'),
        two_decimal_places,
    ])
    quantity = IntegerField('Кількість на складі', validators=[
        InputRequired(message='Вкажіть кількість.'),
        NumberRange(min=0, message='Кількість не може бути від’ємною.'),
    ])
    category = SelectField('Категорія', coerce=int)
    is_active = BooleanField('Показувати в каталозі', default=True)
    image = FileField('Зображення', validators=[
        Optional(),
        FileAllowed(['png', 'jpg', 'jpeg'], 'Дозволені лише PNG, JPG, JPEG.'),
        max_image_size,
        is_real_image,
    ])
    submit = SubmitField('Зберегти')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        categories = db.session.scalars(db.select(Category).order_by(Category.name)).all()
        self.category.choices = [(0, '— без категорії —')] + [(c.id, c.name) for c in categories]


class DeleteForm(FlaskForm):
    submit = SubmitField('Видалити')