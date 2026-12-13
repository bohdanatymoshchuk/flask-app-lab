from flask_login import UserMixin
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db, bcrypt, login_manager


class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(128), nullable=False)
    posts: Mapped[list['Post']] = relationship(
        back_populates='user', cascade='all, delete-orphan')
    role: Mapped[str] = mapped_column(String(20), nullable=False, default='customer',
                                      server_default='customer')
    wishlist: Mapped[list['Product']] = relationship(secondary='wishlist_items',
                                                     back_populates='wished_by')
    orders: Mapped[list['Order']] = relationship(back_populates='user')

    @property
    def is_admin(self):
        return self.role == 'admin'

    def __repr__(self):
        return f"User('{self.email}')"
    
    @staticmethod
    def hash_password(password: str) -> str:
        return bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password: str) -> bool:
        try:
            return bcrypt.check_password_hash(self.password, password)
        except ValueError:
            return False
        
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))