"""Add encrypted storage for manually submitted hardware identifiers."""
from alembic import op
import sqlalchemy as sa
revision = "0002_encrypted_identifier"
down_revision = "0001_identity_device"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("hardware_identifiers")}
    if "value_encrypted" not in columns:
        op.add_column("hardware_identifiers", sa.Column("value_encrypted", sa.Text(), nullable=True))

def downgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("hardware_identifiers")}
    if "value_encrypted" in columns:
        op.drop_column("hardware_identifiers", "value_encrypted")
