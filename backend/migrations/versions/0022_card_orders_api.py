"""shop orders (Claude activation and accounts) can be bought through the public API: like Mac orders they remember
the API key, the Idempotency-Key with a fingerprint of the request, and the customer's own reference

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-05 19:30:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0022'
down_revision = '0021'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('card_orders', sa.Column('api_key_id', sa.Integer(), sa.ForeignKey('api_keys.id'), nullable=True))
    op.add_column('card_orders', sa.Column('idempotency_key', sa.String(length=64), nullable=True))
    op.add_column('card_orders', sa.Column('idempotency_hash', sa.String(length=64), nullable=True))
    op.add_column('card_orders', sa.Column('reference', sa.String(length=64), nullable=True))
    op.create_unique_constraint('uq_card_orders_user_idempotency', 'card_orders', ['user_id', 'idempotency_key'])
    op.create_index('ix_card_orders_user_reference', 'card_orders', ['user_id', 'reference'])


def downgrade():
    op.drop_index('ix_card_orders_user_reference', table_name='card_orders')
    op.drop_constraint('uq_card_orders_user_idempotency', 'card_orders', type_='unique')
    op.drop_column('card_orders', 'reference')
    op.drop_column('card_orders', 'idempotency_hash')
    op.drop_column('card_orders', 'idempotency_key')
    op.drop_column('card_orders', 'api_key_id')
