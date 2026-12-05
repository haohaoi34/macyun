"""card products can be featured on the home page and carry a small label (new, popular, offer, our pick);
an option of a product (a membership's length, a card's face value) can be named in English as well

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-05 14:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0014'
down_revision = '0013'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('card_products', sa.Column('featured', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('card_products', sa.Column('badge', sa.String(length=12), nullable=True))
    op.add_column('card_skus', sa.Column('label_en', sa.String(length=60), nullable=True))
    op.add_column('card_orders', sa.Column('sku_label_en', sa.String(length=60), nullable=True))


def downgrade():
    op.drop_column('card_orders', 'sku_label_en')
    op.drop_column('card_skus', 'label_en')
    op.drop_column('card_products', 'badge')
    op.drop_column('card_products', 'featured')
