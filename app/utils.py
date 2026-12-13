import os
import uuid
from functools import wraps

import bleach
from flask import abort, current_app, request
from flask_login import current_user, login_required
from flask_wtf.csrf import validate_csrf
from PIL import Image
from werkzeug.datastructures import FileStorage
from wtforms import ValidationError

ALLOWED_TAGS = ['p', 'br', 'strong', 'b', 'em', 'i', 'u', 'ul', 'ol', 'li',
                'h2', 'h3', 'h4', 'a', 'blockquote', 'span']
ALLOWED_ATTRIBUTES = {'a': ['href', 'title', 'target', 'rel']}
ALLOWED_PROTOCOLS = ['http', 'https', 'mailto']


def sanitize_html(html):
    """Залишає лише дозволені теги: захист від XSS у форматованих описах."""
    return bleach.clean(html or '', tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES,
                        protocols=ALLOWED_PROTOCOLS, strip=True)


def admin_required(view):
    """Доступ лише для авторизованих адміністраторів (інакше 403)."""
    @login_required
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def csrf_protect(view):
    """CSRF-перевірка для POST без FlaskForm: токен у полі csrf_token або в заголовку X-CSRFToken."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_app.config.get('WTF_CSRF_ENABLED', True):
            token = request.form.get('csrf_token') or request.headers.get('X-CSRFToken')
            try:
                validate_csrf(token)
            except ValidationError:
                abort(400, 'Недійсний CSRF-токен.')
        return view(*args, **kwargs)
    return wrapped


def has_upload(file_field):
    return isinstance(file_field.data, FileStorage) and bool(file_field.data.filename)


def save_image(file_storage, max_side=1200):
    """Перевіряє, зменшує й зберігає зображення під UUID-іменем. Повертає відносний шлях."""
    ext = file_storage.filename.rsplit('.', 1)[-1].lower()
    filename = f'{uuid.uuid4().hex}.{ext}'
    folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(folder, exist_ok=True)

    file_storage.stream.seek(0)
    img = Image.open(file_storage.stream)
    img.thumbnail((max_side, max_side))
    if ext in ('jpg', 'jpeg') and img.mode not in ('RGB', 'L'):
        img = img.convert('RGB')
    img.save(os.path.join(folder, filename))
    return f'uploads/{filename}'


def delete_image(rel_path):
    if not rel_path:
        return
    path = os.path.join(current_app.config['UPLOAD_FOLDER'], os.path.basename(rel_path))
    if os.path.isfile(path):
        os.remove(path)