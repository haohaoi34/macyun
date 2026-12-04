"""account balance, credit line, top-ups, API access and API keys, USDT payments, Telegram notifications

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-03 16:30:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def _pay_columns(table):
    op.add_column(table, sa.Column('pay_ref', sa.String(length=64), nullable=True))
    op.add_column(table, sa.Column('pay_url', sa.Text(), nullable=True))
    op.add_column(table, sa.Column('pay_expires', TS, nullable=True))
    op.add_column(table, sa.Column('pay_attempt', sa.Integer(), nullable=False, server_default='0'))


def upgrade():
    op.add_column('users', sa.Column('balance', sa.BigInteger(), nullable=False, server_default='0'))
    op.add_column('users', sa.Column('credit_limit', sa.BigInteger(), nullable=False, server_default='0'))
    op.add_column('users', sa.Column('debt_since', TS, nullable=True))
    op.add_column('users', sa.Column('overdue_notified', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('users', sa.Column('api_access', sa.String(length=16), nullable=False, server_default='none'))

    op.create_table(
        'api_keys',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('name', sa.String(length=60), nullable=False),
        sa.Column('prefix', sa.String(length=24), nullable=False),
        sa.Column('last4', sa.String(length=4), nullable=False),
        sa.Column('key_hash', sa.String(length=64), nullable=False),
        sa.Column('scope', sa.String(length=8), nullable=False),
        sa.Column('allowed_ips', sa.Text(), nullable=True),
        sa.Column('created_at', TS, nullable=False),
        sa.Column('last_used_at', TS, nullable=True),
        sa.Column('last_used_ip', sa.String(length=64), nullable=True),
        sa.Column('revoked_at', TS, nullable=True),
    )
    op.create_index('ix_api_keys_user_id', 'api_keys', ['user_id'])
    op.create_index('ix_api_keys_key_hash', 'api_keys', ['key_hash'], unique=True)

    op.add_column('orders', sa.Column('api_key_id', sa.Integer(), sa.ForeignKey('api_keys.id'), nullable=True))
    op.add_column('orders', sa.Column('idempotency_key', sa.String(length=64), nullable=True))
    for t in ('orders',):
        _pay_columns(t)
    op.create_unique_constraint('uq_orders_user_idempotency', 'orders', ['user_id', 'idempotency_key'])

    op.create_table(
        'topups',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('no', sa.String(length=32), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('rate', sa.String(length=16), nullable=False),
        sa.Column('amount_cny', sa.BigInteger(), nullable=False),
        sa.Column('pay_method', sa.String(length=16), nullable=False),
        sa.Column('pay_ref', sa.String(length=64), nullable=True),
        sa.Column('pay_url', sa.Text(), nullable=True),
        sa.Column('pay_expires', TS, nullable=True),
        sa.Column('pay_attempt', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('lang', sa.String(length=8), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('trade_no', sa.String(length=64), nullable=True),
        sa.Column('pay_raw', sa.JSON(), nullable=True),
        sa.Column('created_at', TS, nullable=False),
        sa.Column('paid_at', TS, nullable=True),
    )
    op.create_index('ix_topups_no', 'topups', ['no'], unique=True)
    op.create_index('ix_topups_user_id', 'topups', ['user_id'])
    op.create_index('ix_topups_status', 'topups', ['status'])

    op.create_table(
        'balance_txns',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('kind', sa.String(length=16), nullable=False),
        sa.Column('amount', sa.BigInteger(), nullable=False),
        sa.Column('balance_after', sa.BigInteger(), nullable=False),
        sa.Column('order_id', sa.Integer(), sa.ForeignKey('orders.id'), nullable=True),
        sa.Column('topup_id', sa.Integer(), sa.ForeignKey('topups.id'), nullable=True),
        sa.Column('actor_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('created_at', TS, nullable=False),
    )
    op.create_index('ix_balance_txns_user_id', 'balance_txns', ['user_id'])
    op.create_index('ix_balance_txns_created_at', 'balance_txns', ['created_at'])

    op.create_table(
        'api_applications',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('company', sa.String(length=160), nullable=True),
        sa.Column('website', sa.String(length=255), nullable=True),
        sa.Column('use_case', sa.Text(), nullable=False),
        sa.Column('volume', sa.String(length=32), nullable=True),
        sa.Column('contact', sa.String(length=120), nullable=True),
        sa.Column('lang', sa.String(length=8), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('review_note', sa.Text(), nullable=True),
        sa.Column('reviewer_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('created_at', TS, nullable=False),
        sa.Column('reviewed_at', TS, nullable=True),
    )
    op.create_index('ix_api_applications_user_id', 'api_applications', ['user_id'])
    op.create_index('ix_api_applications_status', 'api_applications', ['status'])

    op.create_table(
        'tg_recipients',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('chat_id', sa.String(length=32), nullable=False),
        sa.Column('label', sa.String(length=80), nullable=False),
        sa.Column('events', sa.JSON(), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False),
        sa.Column('created_at', TS, nullable=False),
    )
    op.create_table(
        'tg_messages',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('chat_id', sa.String(length=32), nullable=False),
        sa.Column('label', sa.String(length=80), nullable=True),
        sa.Column('event', sa.String(length=16), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_at', TS, nullable=False),
        sa.Column('sent_at', TS, nullable=True),
    )
    op.create_index('ix_tg_messages_status', 'tg_messages', ['status'])


def downgrade():
    op.drop_index('ix_tg_messages_status', table_name='tg_messages')
    op.drop_table('tg_messages')
    op.drop_table('tg_recipients')
    for col in ('pay_attempt', 'pay_expires', 'pay_url', 'pay_ref'):
        op.drop_column('orders', col)
    op.drop_index('ix_api_applications_status', table_name='api_applications')
    op.drop_index('ix_api_applications_user_id', table_name='api_applications')
    op.drop_table('api_applications')
    op.drop_index('ix_balance_txns_created_at', table_name='balance_txns')
    op.drop_index('ix_balance_txns_user_id', table_name='balance_txns')
    op.drop_table('balance_txns')
    op.drop_index('ix_topups_status', table_name='topups')
    op.drop_index('ix_topups_user_id', table_name='topups')
    op.drop_index('ix_topups_no', table_name='topups')
    op.drop_table('topups')
    op.drop_constraint('uq_orders_user_idempotency', 'orders', type_='unique')
    op.drop_column('orders', 'idempotency_key')
    op.drop_column('orders', 'api_key_id')
    op.drop_index('ix_api_keys_key_hash', table_name='api_keys')
    op.drop_index('ix_api_keys_user_id', table_name='api_keys')
    op.drop_table('api_keys')
    for col in ('api_access', 'overdue_notified', 'debt_since', 'credit_limit', 'balance'):
        op.drop_column('users', col)
