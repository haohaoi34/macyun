"""security hardening: separate back-office sessions, machine wipe check, expiry reminders, payment and refund records,
API order references

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-03 17:40:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade():
    op.add_column('sessions', sa.Column('kind', sa.String(length=8), nullable=False, server_default='user'))
    op.add_column('sessions', sa.Column('mfa', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('sessions', sa.Column('last_seen_at', TS, nullable=True))
    op.add_column('sessions', sa.Column('verified_until', TS, nullable=True))
    # Every admin signs in again: sessions made before this release could have skipped the authenticator code.
    op.execute("DELETE FROM sessions WHERE user_id IN (SELECT id FROM users WHERE role = 'admin')")

    op.add_column('machines', sa.Column('dirty', sa.Boolean(), nullable=False, server_default='false'))
    op.execute("UPDATE machines SET dirty = true WHERE status IN ('recycle', 'maintenance') "
               "AND id IN (SELECT machine_id FROM devices WHERE machine_id IS NOT NULL)")
    op.create_index('uq_machines_label', 'machines', ['label'], unique=True)

    op.add_column('devices', sa.Column('reminded_days', sa.Integer(), nullable=True))

    op.add_column('orders', sa.Column('pay_refs', sa.Text(), nullable=True))
    op.add_column('orders', sa.Column('idempotency_hash', sa.String(length=64), nullable=True))
    op.add_column('orders', sa.Column('reference', sa.String(length=64), nullable=True))
    op.add_column('orders', sa.Column('refund_amount', sa.BigInteger(), nullable=True))
    op.add_column('orders', sa.Column('refund_ref', sa.String(length=120), nullable=True))
    op.execute('UPDATE orders SET pay_refs = pay_ref WHERE pay_ref IS NOT NULL')
    op.create_index('ix_orders_user_reference', 'orders', ['user_id', 'reference'])

    op.add_column('topups', sa.Column('pay_refs', sa.Text(), nullable=True))
    op.execute('UPDATE topups SET pay_refs = pay_ref WHERE pay_ref IS NOT NULL')

    # Every Telegram recipient that already gets alerts also gets the new security messages.
    import json
    conn = op.get_bind()
    for rid, events in conn.execute(sa.text('SELECT id, events FROM tg_recipients')).fetchall():
        ev = events if isinstance(events, list) else json.loads(events or '[]')
        if 'alert' in ev and 'security' not in ev:
            conn.execute(sa.text('UPDATE tg_recipients SET events = CAST(:e AS json) WHERE id = :i'),
                         {'e': json.dumps(ev + ['security']), 'i': rid})


def downgrade():
    op.drop_column('topups', 'pay_refs')
    op.drop_index('ix_orders_user_reference', table_name='orders')
    for c in ('refund_ref', 'refund_amount', 'reference', 'idempotency_hash', 'pay_refs'):
        op.drop_column('orders', c)
    op.drop_column('devices', 'reminded_days')
    op.drop_index('uq_machines_label', table_name='machines')
    op.drop_column('machines', 'dirty')
    for c in ('verified_until', 'last_seen_at', 'mfa', 'kind'):
        op.drop_column('sessions', c)
