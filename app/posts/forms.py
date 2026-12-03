from datetime import datetime

from flask_wtf import FlaskForm
from wtforms import (StringField, TextAreaField, BooleanField, SelectField,
                     DateTimeLocalField, SubmitField)
from wtforms.validators import DataRequired, Length

CATEGORIES = [
    ('news', 'Новина'),
    ('publication', 'Публікація'),
    ('tech', 'Технології'),
    ('other', 'Інше'),
]


class PostForm(FlaskForm):
    title = StringField('Заголовок', validators=[
        DataRequired(message='Вкажіть заголовок.'),
        Length(min=3, max=150, message='Заголовок має містити від 3 до 150 символів.'),
    ])
    content = TextAreaField('Текст поста', render_kw={'rows': 6}, validators=[
        DataRequired(message='Додайте текст поста.'),
        Length(min=10, message='Текст має містити щонайменше 10 символів.'),
    ])
    enabled = BooleanField('Показувати на сайті', default=True)
    publish_date = DateTimeLocalField(
        'Дата публікації', format='%Y-%m-%dT%H:%M', default=datetime.now,
        validators=[DataRequired(message='Вкажіть дату публікації.')],
    )
    category = SelectField('Категорія', choices=CATEGORIES, validators=[
        DataRequired(message='Оберіть категорію.'),
    ])
    submit = SubmitField('Зберегти')


class DeleteForm(FlaskForm):
    """Порожня форма, потрібна для CSRF-токена на сторінці підтвердження видалення."""
    submit = SubmitField('Так, видалити')