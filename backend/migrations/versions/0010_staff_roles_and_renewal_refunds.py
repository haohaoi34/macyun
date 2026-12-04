"""Persist legacy administrator roles and track the renewal reversal."""
from alembic import op
import sqlalchemy as sa

revision = '0010'
down_revision = '0009'
branch_labels = None
depends_on = None


def upgrade():
    # Before this migration, NULL on any administrator explicitly meant owner.
    op.execute("UPDATE users SET admin_role = 'owner' WHERE role = 'admin' AND admin_role IS NULL")
    op.add_column('orders', sa.Column('renewal_reversed', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.execute("UPDATE orders SET renewal_reversed = true WHERE kind = 'renew' AND status = 'refunded'")
    op.add_column('users', sa.Column('terms_version', sa.String(32), nullable=True))
    op.add_column('users', sa.Column('terms_accepted_at', sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        'financial_approvals',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('target', sa.String(40), nullable=False),
        sa.Column('action', sa.String(24), nullable=False),
        sa.Column('reference_key', sa.String(160), unique=True),
        sa.Column('details', sa.JSON(), nullable=False),
        sa.Column('submitted_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('approved_by', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('approved_at', sa.DateTime(timezone=True)),
    )
    op.create_index('ix_financial_approvals_target', 'financial_approvals', ['target'])


def downgrade():
    op.drop_table('financial_approvals')
    op.drop_column('users', 'terms_accepted_at')
    op.drop_column('users', 'terms_version')
    op.drop_column('orders', 'renewal_reversed')
