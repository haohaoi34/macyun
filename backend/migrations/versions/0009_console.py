"""operations screen and customer centre: screen accounts bound to addresses, customer two-step sign-in and notification
choices, device nicknames, unread ticket replies, hourly machine metrics for 30 / 90-day charts

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-04 04:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade():
    op.add_column('users', sa.Column('admin_ips', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('recovery_codes', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('notify', sa.JSON(), nullable=True))
    op.add_column('devices', sa.Column('name', sa.String(length=40), nullable=True))
    op.add_column('tickets', sa.Column('user_seen_at', TS, nullable=True))
    op.create_table(
        'machine_metrics_hourly',
        sa.Column('machine_id', sa.Integer(), sa.ForeignKey('machines.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('hour', TS, primary_key=True),
        sa.Column('samples', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('cpu', sa.Float(), nullable=True),
        sa.Column('cpu_max', sa.Float(), nullable=True),
        sa.Column('mem', sa.Float(), nullable=True),
        sa.Column('disk', sa.Float(), nullable=True),
        sa.Column('gpu', sa.Float(), nullable=True),
        sa.Column('rx', sa.BigInteger(), nullable=True),
        sa.Column('tx', sa.BigInteger(), nullable=True),
    )
    op.create_index('ix_machine_metrics_hourly_hour', 'machine_metrics_hourly', ['hour'])
    # the operations screen sums payments by day
    op.create_index('ix_orders_paid_at', 'orders', ['paid_at'])


def downgrade():
    op.drop_index('ix_orders_paid_at', table_name='orders')
    op.drop_index('ix_machine_metrics_hourly_hour', table_name='machine_metrics_hourly')
    op.drop_table('machine_metrics_hourly')
    op.drop_column('tickets', 'user_seen_at')
    op.drop_column('devices', 'name')
    op.drop_column('users', 'notify')
    op.drop_column('users', 'recovery_codes')
    op.drop_column('users', 'admin_ips')
