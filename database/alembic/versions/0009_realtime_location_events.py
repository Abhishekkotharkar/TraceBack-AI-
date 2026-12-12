"""Add stable per-installation location event identities for retry deduplication."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0009_realtime_location_events"
down_revision = "0008_rie_history"
branch_labels = None
depends_on = None


def upgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("locations")}
    if "client_event_id" not in columns:
        op.add_column("locations", sa.Column("client_event_id", postgresql.UUID(as_uuid=True), nullable=True))
        op.execute("UPDATE locations SET client_event_id = md5(random()::text || clock_timestamp()::text || id::text)::uuid WHERE client_event_id IS NULL")
        op.alter_column("locations", "client_event_id", nullable=False)
    constraints = {constraint["name"] for constraint in sa.inspect(op.get_bind()).get_unique_constraints("locations")}
    if "uq_location_installation_event" not in constraints:
        op.create_unique_constraint("uq_location_installation_event", "locations", ["installation_id", "client_event_id"])


def downgrade():
    constraints = {constraint["name"] for constraint in sa.inspect(op.get_bind()).get_unique_constraints("locations")}
    if "uq_location_installation_event" in constraints:
        op.drop_constraint("uq_location_installation_event", "locations", type_="unique")
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("locations")}
    if "client_event_id" in columns:
        op.drop_column("locations", "client_event_id")
