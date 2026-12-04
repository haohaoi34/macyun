"""Persist browser checkout intents, payment attempts and callback receipts."""
from alembic import op
import sqlalchemy as sa

revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('browser_checkouts',
                    sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), primary_key=True),
                    sa.Column('key', sa.String(64), primary_key=True),
                    sa.Column('request_hash', sa.String(64), nullable=False),
                    sa.Column('local_no', sa.String(32), nullable=False),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_table('payment_attempts',
                    sa.Column('id', sa.Integer(), primary_key=True),
                    sa.Column('local_no', sa.String(32), nullable=False),
                    sa.Column('provider', sa.String(16), nullable=False),
                    sa.Column('merchant', sa.String(100), nullable=False),
                    sa.Column('merchant_order', sa.String(64), nullable=False),
                    sa.Column('gateway', sa.Text(), nullable=False),
                    sa.Column('trade_no', sa.String(128)),
                    sa.Column('currency', sa.String(3), nullable=False),
                    sa.Column('amount', sa.BigInteger(), nullable=False),
                    sa.Column('token', sa.String(32)),
                    sa.Column('network', sa.String(32)),
                    sa.Column('address', sa.String(200)),
                    sa.Column('token_amount', sa.String(64)),
                    sa.Column('state', sa.String(16), nullable=False),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint('provider', 'merchant', 'merchant_order', name='uq_payment_attempt_merchant_order'),
                    sa.UniqueConstraint('provider', 'merchant', 'trade_no', name='uq_payment_attempt_trade'))
    op.create_index('ix_payment_attempts_local_no', 'payment_attempts', ['local_no'])
    op.create_table('payment_receipts',
                    sa.Column('id', sa.Integer(), primary_key=True),
                    sa.Column('provider', sa.String(16), nullable=False),
                    sa.Column('merchant', sa.String(100), nullable=False),
                    sa.Column('trade_no', sa.String(128), nullable=False),
                    sa.Column('merchant_order', sa.String(64), nullable=False),
                    sa.Column('local_no', sa.String(32), nullable=False),
                    sa.Column('evidence', sa.JSON(), nullable=False),
                    sa.Column('state', sa.String(16), nullable=False),
                    sa.Column('reason', sa.String(80)),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('reviewed_at', sa.DateTime(timezone=True)),
                    sa.Column('next_at', sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint('provider', 'merchant', 'trade_no', name='uq_payment_receipt_trade'))
    op.create_index('ix_payment_receipts_local_no', 'payment_receipts', ['local_no'])
    op.create_index('ix_payment_receipts_due', 'payment_receipts', ['state', 'next_at'])
    op.create_index('uq_devices_current_machine', 'devices', ['machine_id'], unique=True,
                    postgresql_where=sa.text("status IN ('active', 'expired')"),
                    sqlite_where=sa.text("status IN ('active', 'expired')"))


def downgrade():
    op.drop_index('uq_devices_current_machine', table_name='devices')
    op.drop_table('payment_receipts')
    op.drop_table('payment_attempts')
    op.drop_table('browser_checkouts')
