"""admin roles, customer discounts (rent / AI), auto-renewal, erase check for re-used Macs, ledger and audit-log safeguards

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-03 19:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade():
    op.add_column('users', sa.Column('admin_role', sa.String(length=16), nullable=True))
    op.add_column('users', sa.Column('rent_discount_pct', sa.Integer(), nullable=True))
    op.add_column('users', sa.Column('ai_discount_pct', sa.Integer(), nullable=True))
    op.add_column('users', sa.Column('discount_until', TS, nullable=True))
    op.add_column('users', sa.Column('discount_note', sa.String(length=200), nullable=True))
    op.create_check_constraint('ck_users_discount_pct', 'users',
                               '(rent_discount_pct IS NULL OR rent_discount_pct BETWEEN 0 AND 100) AND '
                               '(ai_discount_pct IS NULL OR ai_discount_pct BETWEEN 0 AND 100)')
    # The balance never goes below the credit line, whatever code path writes it.
    op.create_check_constraint('ck_users_balance_credit', 'users', 'credit_limit >= 0 AND balance >= -credit_limit')
    op.add_column('orders', sa.Column('discount_source', sa.String(length=8), nullable=True))
    op.add_column('orders', sa.Column('ai_discount', sa.Integer(), nullable=False, server_default='0'))
    op.execute("UPDATE orders SET discount_source = 'code' WHERE discount > 0 AND discount_code IS NOT NULL")
    op.create_check_constraint('ck_orders_refund', 'orders', 'refund_amount IS NULL OR (refund_amount > 0 AND refund_amount <= total)')
    op.add_column('orders', sa.Column('late_notified', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('devices', sa.Column('auto_renew', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('devices', sa.Column('auto_renew_tried', TS, nullable=True))
    op.add_column('machines', sa.Column('released_at', TS, nullable=True))
    op.add_column('machines', sa.Column('setup_done_at', TS, nullable=True))
    # The operation log can be added to, never changed or emptied, by the application's database user.
    op.execute("""
        CREATE OR REPLACE FUNCTION audit_log_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'audit_log is append-only';
        END $$;
    """)
    op.execute("CREATE TRIGGER audit_log_no_change BEFORE UPDATE OR DELETE ON audit_log FOR EACH ROW EXECUTE FUNCTION audit_log_append_only()")
    op.execute("CREATE TRIGGER audit_log_no_truncate BEFORE TRUNCATE ON audit_log FOR EACH STATEMENT EXECUTE FUNCTION audit_log_append_only()")


def downgrade():
    op.execute('DROP TRIGGER IF EXISTS audit_log_no_truncate ON audit_log')
    op.execute('DROP TRIGGER IF EXISTS audit_log_no_change ON audit_log')
    op.execute('DROP FUNCTION IF EXISTS audit_log_append_only()')
    op.drop_column('machines', 'setup_done_at')
    op.drop_column('machines', 'released_at')
    op.drop_column('devices', 'auto_renew_tried')
    op.drop_column('devices', 'auto_renew')
    op.drop_column('orders', 'late_notified')
    op.drop_constraint('ck_orders_refund', 'orders', type_='check')
    op.drop_column('orders', 'ai_discount')
    op.drop_column('orders', 'discount_source')
    op.drop_constraint('ck_users_balance_credit', 'users', type_='check')
    op.drop_constraint('ck_users_discount_pct', 'users', type_='check')
    op.drop_column('users', 'discount_note')
    op.drop_column('users', 'discount_until')
    op.drop_column('users', 'ai_discount_pct')
    op.drop_column('users', 'rent_discount_pct')
    op.drop_column('users', 'admin_role')
