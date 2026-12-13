from datetime import datetime
from typing import Optional

from flask import current_app
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db

wishlist_items = db.Table(
    'wishlist_items',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),
)


class Category(db.Model):
    __tablename__ = 'categories'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    products: Mapped[list['Product']] = relationship(back_populates='category')

    def __str__(self):
        return self.name


class Product(db.Model):
    __tablename__ = 'products'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default='')
    price: Mapped[float] = mapped_column(Float, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default='0')
    image: Mapped[Optional[str]] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default='1')
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    category_id: Mapped[Optional[int]] = mapped_column(ForeignKey('categories.id'))
    category: Mapped[Optional['Category']] = relationship(back_populates='products')

    wished_by: Mapped[list['User']] = relationship(secondary=wishlist_items, back_populates='wishlist')

    @property
    def in_stock(self):
        return self.quantity > 0

    @property
    def is_low_stock(self):
        return 0 < self.quantity <= current_app.config.get('LOW_STOCK_THRESHOLD', 5)

    def __str__(self):
        return self.name
