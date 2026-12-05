"""buying without an account: orders and card orders placed with only an email, guest accounts that a sign-up claims

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-05 11:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0012'
down_revision = '0011'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('users', sa.Column('claimed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('orders', sa.Column('guest', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('card_orders', sa.Column('guest', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('card_orders', sa.Column('contact', sa.String(length=120), nullable=True))
    op.create_index('ix_users_status', 'users', ['status'])


def downgrade():
    op.drop_index('ix_users_status', table_name='users')
    op.drop_column('card_orders', 'contact')
    op.drop_column('card_orders', 'guest')
    op.drop_column('orders', 'guest')
    op.drop_column('users', 'claimed_at')
