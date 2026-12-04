"""email system: HTML part and settings links on out_mail, retries with a delay, addresses that bounced, payment
reminders for unpaid orders and the last reminder before an ended rental's data is erased

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-04 08:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0014'
down_revision = '0013'
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade():
    op.add_column('out_mail', sa.Column('html', sa.Text(), nullable=True))
    op.add_column('out_mail', sa.Column('user_id', sa.Integer(), nullable=True))
    op.add_column('out_mail', sa.Column('pref', sa.String(length=16), nullable=True))
    op.add_column('out_mail', sa.Column('next_try_at', TS, nullable=True))
    op.create_index('ix_out_mail_user_id', 'out_mail', ['user_id'])
    op.create_table(
        'mail_suppression',
        sa.Column('email', sa.String(length=254), primary_key=True),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('source', sa.String(length=16), nullable=False, server_default='bounce'),
        sa.Column('created_at', TS, nullable=False, server_default=sa.func.now()),
    )
    op.add_column('orders', sa.Column('pay_reminded', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('devices', sa.Column('wipe_warned', sa.Boolean(), nullable=False, server_default=sa.false()))
    # orders and devices that already existed need no reminders for steps they are past
    op.execute("UPDATE orders SET pay_reminded = true WHERE status <> 'unpaid'")
    op.execute("UPDATE devices SET wipe_warned = true WHERE status = 'released'")


def downgrade():
    op.drop_column('devices', 'wipe_warned')
    op.drop_column('orders', 'pay_reminded')
    op.drop_table('mail_suppression')
    op.drop_index('ix_out_mail_user_id', 'out_mail')
    op.drop_column('out_mail', 'next_try_at')
    op.drop_column('out_mail', 'pref')
    op.drop_column('out_mail', 'user_id')
    op.drop_column('out_mail', 'html')
