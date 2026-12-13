from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db

ORDER_STATUSES = {
    'new': 'Нове',
    'processing': 'В обробці',
    'shipped': 'Відправлено',
    'completed': 'Виконано',
    'cancelled': 'Скасовано',
}


class PromoCode(db.Model):
    __tablename__ = 'promo_codes'

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    discount_type: Mapped[str] = mapped_column(String(10), nullable=False, default='percent',
                                               server_default='percent')
    value: Mapped[float] = mapped_column(Float, nullable=False)
    min_order_total: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default='0')
    max_uses: Mapped[Optional[int]] = mapped_column(Integer)
    used_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default='0')
    valid_from: Mapped[Optional[datetime]] = mapped_column(DateTime)
    valid_until: Mapped[Optional[datetime]] = mapped_column(DateTime)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default='1')

    def validate(self, subtotal):
        """Повертає текст помилки або None, якщо промокод можна застосувати."""
        now = datetime.utcnow()
        if not self.is_active:
            return 'Промокод неактивний.'
        if self.valid_from and now < self.valid_from:
            return 'Промокод ще не діє.'
        if self.valid_until and now > self.valid_until:
            return 'Термін дії промокоду минув.'
        if self.max_uses is not None and self.used_count >= self.max_uses:
            return 'Ліміт використань промокоду вичерпано.'
        if subtotal < self.min_order_total:
            return f'Мінімальна сума замовлення для цього промокоду: {self.min_order_total:.2f} грн.'
        return None

    def discount_for(self, subtotal):
        """Сума знижки: не більша за суму замовлення."""
        if self.discount_type == 'percent':
            amount = subtotal * self.value / 100
        else:
            amount = self.value
        return round(min(amount, subtotal), 2)

    def __str__(self):
        return self.code


class Order(db.Model):
    __tablename__ = 'orders'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default='new', server_default='new')
    subtotal: Mapped[float] = mapped_column(Float, nullable=False)
    discount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default='0')
    total: Mapped[float] = mapped_column(Float, nullable=False)
    promo_code_id: Mapped[Optional[int]] = mapped_column(ForeignKey('promo_codes.id'))
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    user: Mapped['User'] = relationship(back_populates='orders')
    promo_code: Mapped[Optional['PromoCode']] = relationship()
    items: Mapped[list['OrderItem']] = relationship(back_populates='order',
                                                    cascade='all, delete-orphan')

    @property
    def status_label(self):
        return ORDER_STATUSES.get(self.status, self.status)

    def __str__(self):
        return f'Замовлення №{self.id}'


class OrderItem(db.Model):
    __tablename__ = 'order_items'

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey('orders.id'), nullable=False)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey('products.id'))
    product_name: Mapped[str] = mapped_column(String(100), nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)

    order: Mapped['Order'] = relationship(back_populates='items')
    product: Mapped[Optional['Product']] = relationship()

    @property
    def line_total(self):
        return round(self.unit_price * self.quantity, 2)

    def __str__(self):
        return f'{self.product_name} × {self.quantity}'