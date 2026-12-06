"""store Mac installer approval requests separately from the fleet"""
from alembic import op
import sqlalchemy as sa


revision = '0023'
down_revision = '0022'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'agent_pairings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('token_hash', sa.String(64), unique=True, nullable=False),
        sa.Column('code', sa.String(8), nullable=False),
        sa.Column('serial', sa.String(32), nullable=False),
        sa.Column('hostname', sa.String(80), nullable=False),
        sa.Column('ip', sa.String(64), nullable=False),
        sa.Column('metadata_fields', sa.JSON(), nullable=False),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('machine_id', sa.Integer(), sa.ForeignKey('machines.id', ondelete='SET NULL')),
        sa.Column('sealed_token', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    )
    for column in ('machine_id', 'created_at', 'expires_at'):
        op.create_index('ix_agent_pairings_' + column, 'agent_pairings', [column])


def downgrade():
    op.drop_table('agent_pairings')
