from datetime import datetime

from flask_wtf import FlaskForm
from wtforms import (StringField, TextAreaField, BooleanField, SelectField,
                     DateTimeLocalField, SubmitField)
from wtforms.validators import DataRequired, Length

from app import db
from app.users.models import User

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
    author_id = SelectField('Автор', coerce=int, validators=[
        DataRequired(message='Оберіть автора.'),
    ])
    submit = SubmitField('Зберегти')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        users = db.session.scalars(db.select(User).order_by(User.id)).all()
        self.author_id.choices = [(u.id, u.username) for u in users]

class DeleteForm(FlaskForm):
    submit = SubmitField('Видалити')
