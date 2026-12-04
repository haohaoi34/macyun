"""outage compensation, receipts with billing details, spare machines, reseller webhooks

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-03 20:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade():
    op.add_column('users', sa.Column('bill_name', sa.String(length=120), nullable=True))
    op.add_column('users', sa.Column('bill_company', sa.String(length=160), nullable=True))
    op.add_column('users', sa.Column('bill_tax_id', sa.String(length=64), nullable=True))
    op.add_column('users', sa.Column('bill_address', sa.Text(), nullable=True))
    op.add_column('machines', sa.Column('spare', sa.Boolean(), nullable=False, server_default='false'))

    op.create_table(
        'compensations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('device_id', sa.Integer(), sa.ForeignKey('devices.id'), nullable=False, index=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('machine_id', sa.Integer(), sa.ForeignKey('machines.id'), nullable=True),
        sa.Column('kind', sa.String(length=8), nullable=False),
        sa.Column('outage_from', TS, nullable=True),
        sa.Column('outage_to', TS, nullable=True),
        sa.Column('minutes', sa.Integer(), nullable=False),
        sa.Column('hours', sa.Integer(), nullable=False),
        sa.Column('ends_before', TS, nullable=True),
        sa.Column('ends_after', TS, nullable=True),
        sa.Column('note', sa.String(length=200), nullable=True),
        sa.Column('actor_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('created_at', TS, nullable=False),
        sa.Column('revoked_at', TS, nullable=True),
        sa.CheckConstraint('hours > 0 AND hours <= 2160', name='ck_compensations_hours'),
    )

    op.create_table(
        'invoices',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('no', sa.String(length=32), nullable=False, unique=True, index=True),
        sa.Column('kind', sa.String(length=8), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('order_id', sa.Integer(), sa.ForeignKey('orders.id'), nullable=True, unique=True),
        sa.Column('topup_id', sa.Integer(), sa.ForeignKey('topups.id'), nullable=True, unique=True),
        sa.Column('amount', sa.BigInteger(), nullable=False),
        sa.Column('billing', sa.JSON(), nullable=True),
        sa.Column('seller', sa.JSON(), nullable=True),
        sa.Column('issued_at', TS, nullable=False),
        sa.CheckConstraint('(order_id IS NULL) <> (topup_id IS NULL)', name='ck_invoices_one_source'),
    )

    op.create_table(
        'webhooks',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('url', sa.String(length=500), nullable=False),
        sa.Column('secret', sa.Text(), nullable=False),
        sa.Column('events', sa.JSON(), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('disabled_reason', sa.String(length=200), nullable=True),
        sa.Column('fails', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_ok_at', TS, nullable=True),
        sa.Column('last_error', sa.String(length=300), nullable=True),
        sa.Column('created_at', TS, nullable=False),
    )
    op.create_table(
        'webhook_deliveries',
        sa.Column('id', sa.BigInteger(), primary_key=True),
        sa.Column('webhook_id', sa.Integer(), sa.ForeignKey('webhooks.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('event_id', sa.String(length=40), nullable=False),
        sa.Column('event', sa.String(length=40), nullable=False),
        sa.Column('payload', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=12), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('next_at', TS, nullable=False),
        sa.Column('response_code', sa.Integer(), nullable=True),
        sa.Column('error', sa.String(length=300), nullable=True),
        sa.Column('created_at', TS, nullable=False),
        sa.Column('sent_at', TS, nullable=True),
    )
    op.create_index('ix_webhook_deliveries_due', 'webhook_deliveries', ['status', 'next_at'])


def downgrade():
    op.drop_index('ix_webhook_deliveries_due', table_name='webhook_deliveries')
    op.drop_table('webhook_deliveries')
    op.drop_table('webhooks')
    op.drop_table('invoices')
    op.drop_table('compensations')
    op.drop_column('machines', 'spare')
    op.drop_column('users', 'bill_address')
    op.drop_column('users', 'bill_tax_id')
    op.drop_column('users', 'bill_company')
    op.drop_column('users', 'bill_name')
