from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import (DataRequired, Email, Length, EqualTo,
                                ValidationError, Regexp)

from app import db
from app.users.models import User


class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[
        DataRequired(message='Вкажіть username.'),
        Length(min=4, max=14, message='Username має містити від 4 до 14 символів.'),
        Regexp(r'^[A-Za-z][A-Za-z0-9_.]*$',
               message='Username must start with a letter and contain only letters, numbers, dots or underscores.'),
    ])
    email = StringField('Email', validators=[
        DataRequired(message='Вкажіть email.'),
        Email(message='Введіть коректну електронну адресу.'),
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message='Вкажіть пароль.'),
        Length(min=6, message='Пароль має містити щонайменше 6 символів.'),
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(message='Підтвердіть пароль.'),
        EqualTo('password', message='Паролі не збігаються.'),
    ])
    submit = SubmitField('Register')

    def validate_username(self, username):
        user = db.session.scalar(db.select(User).where(User.username == username.data))
        if user:
            raise ValidationError('Цей username вже зайнятий.')

    def validate_email(self, email):
        user = db.session.scalar(db.select(User).where(User.email == email.data))
        if user:
            raise ValidationError('Користувач з таким email вже існує.')


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[
        DataRequired(message='Вкажіть email.'),
        Email(message='Введіть коректну електронну адресу.'),
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message='Вкажіть пароль.'),
    ])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')