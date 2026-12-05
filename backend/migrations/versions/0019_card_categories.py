"""classify digital products in the card shop

Revision ID: 0019
Revises: 0018
"""
from alembic import op
import sqlalchemy as sa


revision = '0019'
down_revision = '0018'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('card_products', sa.Column('category', sa.String(length=16), nullable=False, server_default='other'))
    op.create_check_constraint('ck_card_products_category', 'card_products', "category IN ('membership', 'gift_card', 'other')")


def downgrade():
    op.drop_constraint('ck_card_products_category', 'card_products', type_='check')
    op.drop_column('card_products', 'category')
