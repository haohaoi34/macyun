"""Track authorised webhook replay and lease outbound sends."""
from alembic import op
import sqlalchemy as sa

revision = '0012'
down_revision = '0011'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('webhook_deliveries', sa.Column('replays', sa.Integer(), server_default='0', nullable=False))
    op.add_column('webhook_deliveries', sa.Column('lease_id', sa.String(32)))
    op.create_unique_constraint('uq_webhook_delivery_event', 'webhook_deliveries', ['webhook_id', 'event_id'])


def downgrade():
    op.drop_constraint('uq_webhook_delivery_event', 'webhook_deliveries', type_='unique')
    op.drop_column('webhook_deliveries', 'lease_id')
    op.drop_column('webhook_deliveries', 'replays')
