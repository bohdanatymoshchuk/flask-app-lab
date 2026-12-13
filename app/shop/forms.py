from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, Regexp


class CheckoutForm(FlaskForm):
    full_name = StringField('ПІБ отримувача', validators=[
        DataRequired(message='Вкажіть ім’я та прізвище.'),
        Length(min=3, max=120, message='Від 3 до 120 символів.'),
    ])
    phone = StringField('Телефон', validators=[
        DataRequired(message='Вкажіть телефон.'),
        Regexp(r'^\+380\d{9}$', message='Формат телефону: +380XXXXXXXXX'),
    ])
    address = StringField('Адреса доставки', validators=[
        DataRequired(message='Вкажіть адресу.'),
        Length(min=5, max=255, message='Від 5 до 255 символів.'),
    ])
    comment = TextAreaField('Коментар до замовлення', render_kw={'rows': 3}, validators=[
        Optional(),
        Length(max=500, message='Не більше 500 символів.'),
    ])
    submit = SubmitField('Оформити замовлення')