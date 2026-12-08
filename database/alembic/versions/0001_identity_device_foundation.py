"""Identity and device foundation.

Revision ID: 0001_identity_device
"""
from alembic import op
from app.models import Base
revision="0001_identity_device"
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    Base.metadata.create_all(bind=op.get_bind())
def downgrade():
    Base.metadata.drop_all(bind=op.get_bind())
