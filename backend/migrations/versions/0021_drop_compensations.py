"""outage compensation is gone: the compensations table (rental time given back after an outage, or by hand) is
dropped. Rental time is now extended by hand on the device page in the back office (调整到期时间), which is audited.

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-05 19:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0021'
down_revision = '0020'
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade():
    op.drop_table('compensations')


def downgrade():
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
