from flask import current_app
from flask_mail import Message

from app import mail


def _send(subject, recipient, body):
    try:
        mail.send(Message(subject=subject, recipients=[recipient], body=body))
    except Exception:
        current_app.logger.exception('Не вдалося надіслати лист на %s', recipient)


def _lines(order):
    return '\n'.join(f'  {i.product_name} × {i.quantity} = {i.line_total:.2f} грн' for i in order.items)


def send_order_confirmation(order):
    body = (
        f'Вітаємо, {order.full_name}!\n\n'
        f'Ваше замовлення №{order.id} прийнято.\n\n'
        f'{_lines(order)}\n\n'
        f'Знижка: {order.discount:.2f} грн\n'
        f'До сплати: {order.total:.2f} грн\n\n'
        f'Адреса доставки: {order.address}\n'
    )
    _send(f'Замовлення №{order.id} прийнято', order.user.email, body)


def send_status_change(order):
    body = (
        f'Вітаємо, {order.full_name}!\n\n'
        f'Статус вашого замовлення №{order.id} змінено на «{order.status_label}».\n'
    )
    _send(f'Замовлення №{order.id}: {order.status_label}', order.user.email, body)