"""Rename post to posts

Revision ID: 6c1581658fc5
Revises: b761042b56c7
Create Date: 2026-12-04 22:23:36.332843

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6c1581658fc5'
down_revision = 'b761042b56c7'
branch_labels = None
depends_on = None


def upgrade():
    op.rename_table('post', 'posts')


def downgrade():
    op.rename_table('posts', 'post')
    # ### end Alembic commands ###
