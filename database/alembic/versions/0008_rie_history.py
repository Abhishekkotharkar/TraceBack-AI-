"""Owner-controlled retention preference and history query index."""
from alembic import op
import sqlalchemy as sa
revision = "0008_rie_history"
down_revision = "0007_unverified_contact_phone"
branch_labels = None
depends_on = None

def upgrade():
    inspector = sa.inspect(op.get_bind())
    columns = {c["name"] for c in inspector.get_columns("users")}
    if "location_history_retention_days" not in columns:
        op.add_column("users", sa.Column("location_history_retention_days", sa.SmallInteger(), nullable=False, server_default="7"))
    indexes = {i["name"] for i in sa.inspect(op.get_bind()).get_indexes("locations")}
    if "ix_locations_device_epoch_observed" not in indexes:
        op.create_index("ix_locations_device_epoch_observed", "locations", ["device_id", "ownership_epoch", "observed_at"])
    if "idx_locations_point_gist" not in indexes:
        op.create_index("idx_locations_point_gist", "locations", ["point"], postgresql_using="gist")

def downgrade():
    indexes = {i["name"] for i in sa.inspect(op.get_bind()).get_indexes("locations")}
    if "idx_locations_point_gist" in indexes:
        op.drop_index("idx_locations_point_gist", table_name="locations")
    if "ix_locations_device_epoch_observed" in indexes:
        op.drop_index("ix_locations_device_epoch_observed", table_name="locations")
    columns = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("users")}
    if "location_history_retention_days" in columns:
        op.drop_column("users", "location_history_retention_days")
