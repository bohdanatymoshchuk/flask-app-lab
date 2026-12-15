"""Insert data into products table

Revision ID: 3c7e94d91c2b
Revises: dadccc99b174
Create Date: 2026-12-04 02:41:48.979405

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import table, column

# revision identifiers, used by Alembic.
revision = '3c7e94d91c2b'
down_revision = 'dadccc99b174'
branch_labels = None
depends_on = None


def upgrade():
    categories_table = table('categories', column('id', sa.Integer), column('name', sa.String))

    products_table = table('products',
        column('name', sa.String),
        column('price', sa.Float),
        column('active', sa.Boolean),
        column('category_id', sa.Integer),
    )

    op.bulk_insert(categories_table, [
        {'name': 'Electronics'},
        {'name': 'Books'},
        {'name': 'Clothing'},
    ])

    op.bulk_insert(products_table, [
        {'name': 'Laptop', 'price': 1200.0, 'active': True, 'category_id': 2},
        {'name': 'Smartphone', 'price': 800.0, 'active': True, 'category_id': 2},
        {'name': 'Novel', 'price': 20.0, 'active': True, 'category_id': 3},
        {'name': 'T-Shirt', 'price': 25.0, 'active': False, 'category_id': 4},
    ])


def downgrade():
    op.execute("""
        DELETE FROM products
        WHERE name IN ('Laptop', 'Smartphone', 'Novel', 'T-Shirt');
    """)

    op.execute("""
        DELETE FROM categories
        WHERE name IN ('Electronics', 'Books', 'Clothing');
    """)