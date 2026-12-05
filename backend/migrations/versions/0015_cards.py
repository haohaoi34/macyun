"""digital cards: products and face values, encrypted card codes in import batches, card orders (pre-orders included),
and ledger lines that point at a card order

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-05 09:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0015'
down_revision = '0014'
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade():
    op.create_table(
        'card_products',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('slug', sa.String(length=64), nullable=False, unique=True),
        sa.Column('brand', sa.String(length=60), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('name_en', sa.String(length=120), nullable=False),
        sa.Column('region', sa.String(length=80), nullable=True),
        sa.Column('region_en', sa.String(length=80), nullable=True),
        sa.Column('intro', sa.Text(), nullable=True),
        sa.Column('intro_en', sa.Text(), nullable=True),
        sa.Column('howto', sa.Text(), nullable=True),
        sa.Column('howto_en', sa.Text(), nullable=True),
        sa.Column('pay_methods', sa.String(length=40), nullable=True),
        sa.Column('daily_limit', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('new_user_limit', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('sort', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', TS, nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        'card_skus',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('product_id', sa.Integer(), sa.ForeignKey('card_products.id', ondelete='CASCADE'), nullable=False),
        sa.Column('label', sa.String(length=60), nullable=False),
        sa.Column('price', sa.Integer(), nullable=False),
        sa.Column('max_qty', sa.Integer(), nullable=False, server_default='10'),
        sa.Column('low_stock', sa.Integer(), nullable=False, server_default='5'),
        sa.Column('ship_hours', sa.Integer(), nullable=False, server_default='72'),
        sa.Column('preorder', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('sort', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('low_alerted', sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index('ix_card_skus_product_id', 'card_skus', ['product_id'])
    op.create_table(
        'card_batches',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('sku_id', sa.Integer(), sa.ForeignKey('card_skus.id'), nullable=False),
        sa.Column('count', sa.Integer(), nullable=False),
        sa.Column('cost', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('actor_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('created_at', TS, nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_card_batches_sku_id', 'card_batches', ['sku_id'])
    op.create_table(
        'card_orders',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('no', sa.String(length=32), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('sku_id', sa.Integer(), sa.ForeignKey('card_skus.id'), nullable=False),
        sa.Column('product_name', sa.String(length=120), nullable=False),
        sa.Column('product_name_en', sa.String(length=120), nullable=False),
        sa.Column('sku_label', sa.String(length=60), nullable=False),
        sa.Column('qty', sa.Integer(), nullable=False),
        sa.Column('price', sa.Integer(), nullable=False),
        sa.Column('total', sa.Integer(), nullable=False),
        sa.Column('cost', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('rate', sa.String(length=16), nullable=False),
        sa.Column('total_cny', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('lang', sa.String(length=8), nullable=False, server_default='en'),
        sa.Column('pay_method', sa.String(length=16), nullable=False),
        sa.Column('pay_ref', sa.String(length=64), nullable=True),
        sa.Column('pay_url', sa.Text(), nullable=True),
        sa.Column('pay_expires', TS, nullable=True),
        sa.Column('pay_attempt', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('pay_refs', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=16), nullable=False, server_default='unpaid'),
        sa.Column('trade_no', sa.String(length=64), nullable=True),
        sa.Column('pay_raw', sa.JSON(), nullable=True),
        sa.Column('refund_amount', sa.BigInteger(), nullable=True),
        sa.Column('refund_ref', sa.String(length=120), nullable=True),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('created_at', TS, nullable=False, server_default=sa.func.now()),
        sa.Column('paid_at', TS, nullable=True),
        sa.Column('delivered_at', TS, nullable=True),
        sa.Column('deadline_at', TS, nullable=True),
        sa.Column('alerted', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('revealed_at', TS, nullable=True),
    )
    op.create_index('ix_card_orders_no', 'card_orders', ['no'], unique=True)
    op.create_index('ix_card_orders_user_id', 'card_orders', ['user_id'])
    op.create_index('ix_card_orders_sku_id', 'card_orders', ['sku_id'])
    op.create_index('ix_card_orders_status', 'card_orders', ['status'])
    op.create_index('ix_card_orders_created_at', 'card_orders', ['created_at'])
    op.create_index('ix_card_orders_paid_at', 'card_orders', ['paid_at'])
    op.create_table(
        'card_codes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('sku_id', sa.Integer(), sa.ForeignKey('card_skus.id'), nullable=False),
        sa.Column('batch_id', sa.Integer(), sa.ForeignKey('card_batches.id'), nullable=False),
        sa.Column('secret', sa.Text(), nullable=False),
        sa.Column('fingerprint', sa.String(length=64), nullable=False, unique=True),
        sa.Column('status', sa.String(length=12), nullable=False, server_default='available'),
        sa.Column('order_id', sa.Integer(), sa.ForeignKey('card_orders.id'), nullable=True),
        sa.Column('held_until', TS, nullable=True),
        sa.Column('sold_at', TS, nullable=True),
        sa.Column('void_reason', sa.String(length=200), nullable=True),
        sa.Column('created_at', TS, nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_card_codes_sku_id', 'card_codes', ['sku_id'])
    op.create_index('ix_card_codes_batch_id', 'card_codes', ['batch_id'])
    op.create_index('ix_card_codes_status', 'card_codes', ['status'])
    op.create_index('ix_card_codes_order_id', 'card_codes', ['order_id'])
    op.create_index('ix_card_codes_sku_status', 'card_codes', ['sku_id', 'status'])
    op.add_column('balance_txns', sa.Column('card_order_id', sa.Integer(), sa.ForeignKey('card_orders.id'), nullable=True))


def downgrade():
    op.drop_column('balance_txns', 'card_order_id')
    op.drop_table('card_codes')
    op.drop_table('card_orders')
    op.drop_table('card_batches')
    op.drop_index('ix_card_skus_product_id', table_name='card_skus')
    op.drop_table('card_skus')
    op.drop_table('card_products')
