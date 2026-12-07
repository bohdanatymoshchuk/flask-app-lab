from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session, make_response)

from app import db
from app.users.forms import RegistrationForm, LoginForm
from app.users.models import User

users_bp = Blueprint('users', __name__, template_folder='templates')

USERS_DATA = {
    "admin": "1234",
    "user1": "password"
}

@users_bp.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(db.select(User).where(User.email == form.email.data))
        if user and user.check_password(form.password.data):
            session['username'] = user.username
            flash(f'Вітаю, {user.username}! Ви успішно увійшли.', 'success')
            return redirect(url_for('users.account'))
        flash('Невірний email або пароль.', 'danger')
    return render_template('users/login.html', form=form, title='Вхід')


@users_bp.route('/profile', methods=['GET'])
def profile():
    if 'username' not in session:
        flash('Будь ласка, увійдіть у систему для доступу до профілю!', 'danger')
        return redirect(url_for('users.login'))

    current_cookies = request.cookies
    return render_template('users/profile.html', 
                           title='Профіль', 
                           username=session['username'], 
                           cookies=current_cookies)


@users_bp.route('/logout')
def logout():
    session.pop('username', None)
    flash('Ви вийшли з системи.', 'info')
    return redirect(url_for('users.login'))

@users_bp.route('/add_cookie', methods=['POST'])
def add_cookie():
    if 'username' not in session:
        return redirect(url_for('users.login'))

    key = request.form.get('key')
    value = request.form.get('value')
    max_age = request.form.get('max_age', type=int)

    resp = make_response(redirect(url_for('users.profile')))
    if key and value:
        resp.set_cookie(key, value, max_age=max_age if max_age else 3600)
        flash(f'Кука "{key}" успішно додана!', 'success')
    else:
        flash('Заповніть ключ та значення!', 'warning')
    return resp


@users_bp.route('/delete_cookie', methods=['POST'])
def delete_cookie():
    if 'username' not in session:
        return redirect(url_for('users.login'))

    key = request.form.get('key')
    resp = make_response(redirect(url_for('users.profile')))
    if key:
        resp.delete_cookie(key)
        flash(f'Кука "{key}" успішно видалена!', 'success')
    return resp


@users_bp.route('/delete_all_cookies', methods=['POST'])
def delete_all_cookies():
    if 'username' not in session:
        return redirect(url_for('users.login'))

    resp = make_response(redirect(url_for('users.profile')))
    
    for key in request.cookies:
        if key != 'session':
            resp.delete_cookie(key)
    flash('Усі користувацькі кукі видалено!', 'success')
    return resp

@users_bp.route('/set_theme/<theme>', methods=['GET'])
def set_theme(theme):
    resp = make_response(redirect(url_for('users.profile')))
    if theme in ['light', 'dark']:
        resp.set_cookie('theme', theme, max_age=3600*24*30)
        flash(f'Встановлено тему: {theme}', 'info')
    return resp

@users_bp.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            password=User.hash_password(form.password.data),
        )
        db.session.add(user)
        db.session.commit()
        flash(f'Акаунт створено для {user.username}! Тепер ви можете увійти.', 'success')
        return redirect(url_for('users.login'))
    return render_template('users/register.html', form=form, title='Реєстрація')

@users_bp.route('/account')
def account():
    username = session.get('username')
    if not username:
        flash('Будь ласка, увійдіть у систему.', 'warning')
        return redirect(url_for('users.login'))
    user = db.session.scalar(db.select(User).where(User.username == username))
    return render_template('users/account.html', user=user, title='Акаунт')

@users_bp.route('/list')
def users_list():
    users = db.session.scalars(db.select(User).order_by(User.id)).all()
    return render_template('users/users_list.html', users=users, title='Користувачі')