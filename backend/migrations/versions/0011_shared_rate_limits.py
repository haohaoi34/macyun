"""Shared production request rate limits."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY

revision = '0011'
down_revision = '0010'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('rate_limit_buckets',
                    sa.Column('key_hash', sa.LargeBinary(32), primary_key=True),
                    sa.Column('hits', ARRAY(sa.DateTime(timezone=True)), nullable=False),
                    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_rate_limit_buckets_expiry', 'rate_limit_buckets', ['expires_at'])


def downgrade():
    op.drop_table('rate_limit_buckets')
