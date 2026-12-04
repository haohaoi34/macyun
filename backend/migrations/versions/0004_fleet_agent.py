"""fleet agent: machine monitoring, remote jobs, revenue per machine

(The file keeps the name it was written under; Alembic goes by the revision id below, which runs after 0005.)

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-03 18:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)

MACHINE_COLUMNS = [
    sa.Column('serial', sa.String(length=32), nullable=True),
    sa.Column('agent_token', sa.String(length=64), nullable=True),
    sa.Column('agent_version', sa.String(length=32), nullable=True),
    sa.Column('agent_seen_at', TS, nullable=True),
    sa.Column('agent_ip', sa.String(length=64), nullable=True),
    sa.Column('lan_ip', sa.String(length=64), nullable=True),
    sa.Column('hostname', sa.String(length=80), nullable=True),
    sa.Column('hw_model', sa.String(length=32), nullable=True),
    sa.Column('os_version', sa.String(length=40), nullable=True),
    sa.Column('console_user', sa.String(length=64), nullable=True),
    sa.Column('access', sa.String(length=16), nullable=True),
    sa.Column('activation_lock', sa.Boolean(), nullable=True),
    sa.Column('metrics', sa.JSON(), nullable=True),
    sa.Column('tools', sa.JSON(), nullable=True),
    sa.Column('alerts', sa.JSON(), nullable=True),
    sa.Column('provisioned_at', TS, nullable=True),
    sa.Column('cost_cny', sa.BigInteger(), nullable=True),
    sa.Column('purchased_at', TS, nullable=True),
]


def upgrade():
    for col in MACHINE_COLUMNS:
        op.add_column('machines', col)
    op.create_unique_constraint('uq_machines_serial', 'machines', ['serial'])
    op.create_unique_constraint('uq_machines_agent_token', 'machines', ['agent_token'])

    op.add_column('orders', sa.Column('machine_id', sa.Integer(), sa.ForeignKey('machines.id'), nullable=True))
    op.create_index('ix_orders_machine_id', 'orders', ['machine_id'])
    # Revenue per machine for orders paid before this version: the machine their rental is on now.
    op.execute('UPDATE orders SET machine_id = devices.machine_id FROM devices '
               'WHERE orders.device_id = devices.id AND devices.machine_id IS NOT NULL')

    op.create_table(
        'machine_jobs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('machine_id', sa.Integer(), sa.ForeignKey('machines.id', ondelete='CASCADE'), nullable=False),
        sa.Column('kind', sa.String(length=24), nullable=False),
        sa.Column('reason', sa.String(length=32), nullable=True),
        sa.Column('args', sa.JSON(), nullable=True),
        sa.Column('status', sa.String(length=12), nullable=False),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('result', sa.JSON(), nullable=True),
        sa.Column('actor_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('created_at', TS, nullable=False),
        sa.Column('sent_at', TS, nullable=True),
        sa.Column('done_at', TS, nullable=True),
    )
    op.create_index('ix_machine_jobs_machine_status', 'machine_jobs', ['machine_id', 'status'])

    op.create_table(
        'machine_metrics',
        sa.Column('id', sa.BigInteger(), primary_key=True),
        sa.Column('machine_id', sa.Integer(), sa.ForeignKey('machines.id', ondelete='CASCADE'), nullable=False),
        sa.Column('at', TS, nullable=False),
        sa.Column('cpu', sa.Float(), nullable=True),
        sa.Column('mem', sa.Float(), nullable=True),
        sa.Column('disk', sa.Float(), nullable=True),
        sa.Column('gpu', sa.Float(), nullable=True),
        sa.Column('rx', sa.BigInteger(), nullable=True),
        sa.Column('tx', sa.BigInteger(), nullable=True),
    )
    op.create_index('ix_machine_metrics_machine_at', 'machine_metrics', ['machine_id', 'at'])
    op.create_index('ix_machine_metrics_at', 'machine_metrics', ['at'])


def downgrade():
    op.drop_index('ix_machine_metrics_at', table_name='machine_metrics')
    op.drop_index('ix_machine_metrics_machine_at', table_name='machine_metrics')
    op.drop_table('machine_metrics')
    op.drop_index('ix_machine_jobs_machine_status', table_name='machine_jobs')
    op.drop_table('machine_jobs')
    op.drop_index('ix_orders_machine_id', table_name='orders')
    op.drop_column('orders', 'machine_id')
    op.drop_constraint('uq_machines_agent_token', 'machines', type_='unique')
    op.drop_constraint('uq_machines_serial', 'machines', type_='unique')
    for col in reversed(MACHINE_COLUMNS):
        op.drop_column('machines', col.name)
