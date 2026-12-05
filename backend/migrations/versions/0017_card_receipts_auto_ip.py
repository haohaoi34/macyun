"""receipts for card orders; the address customers connect to can be filled in by the agent

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-05 13:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0017'
down_revision = '0016'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('invoices', sa.Column('card_order_id', sa.Integer(), sa.ForeignKey('card_orders.id'), nullable=True))
    op.create_unique_constraint('uq_invoices_card_order_id', 'invoices', ['card_order_id'])
    # a receipt is for exactly one thing: a Mac order, a card order or a top-up
    op.drop_constraint('ck_invoices_one_source', 'invoices', type_='check')
    op.create_check_constraint('ck_invoices_one_source', 'invoices',
                               '(order_id IS NOT NULL)::int + (card_order_id IS NOT NULL)::int + (topup_id IS NOT NULL)::int = 1')
    op.add_column('machines', sa.Column('ip_auto', sa.Boolean(), nullable=False, server_default='false'))


def downgrade():
    op.drop_column('machines', 'ip_auto')
    op.execute('DELETE FROM invoices WHERE card_order_id IS NOT NULL')
    op.drop_constraint('ck_invoices_one_source', 'invoices', type_='check')
    op.drop_constraint('uq_invoices_card_order_id', 'invoices', type_='unique')
    op.drop_column('invoices', 'card_order_id')
    op.create_check_constraint('ck_invoices_one_source', 'invoices', '(order_id IS NULL) <> (topup_id IS NULL)')
