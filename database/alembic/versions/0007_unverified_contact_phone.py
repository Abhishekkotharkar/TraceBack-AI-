"""Unverified contact number; grants no phone authentication authority."""
from alembic import op
import sqlalchemy as sa
revision = "0007_unverified_contact_phone"
down_revision = "0006_user_registration_profile"
branch_labels = None
depends_on = None
def upgrade():
    if "unverified_phone" not in {c["name"] for c in sa.inspect(op.get_bind()).get_columns("users")}:
        op.add_column("users", sa.Column("unverified_phone", sa.String(16), nullable=True))
def downgrade():
    op.drop_column("users", "unverified_phone")
