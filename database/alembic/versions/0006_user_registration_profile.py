"""Add the minimal account profile fields used at phone registration."""
from alembic import op
import sqlalchemy as sa

revision = "0006_user_registration_profile"
down_revision = "0005_smart_security_rescue"
branch_labels = None
depends_on = None


def upgrade():
    columns = {item["name"] for item in sa.inspect(op.get_bind()).get_columns("users")}
    if "display_name" not in columns:
        op.add_column("users", sa.Column("display_name", sa.String(length=100), nullable=True))


def downgrade():
    columns = {item["name"] for item in sa.inspect(op.get_bind()).get_columns("users")}
    if "display_name" in columns:
        op.drop_column("users", "display_name")
