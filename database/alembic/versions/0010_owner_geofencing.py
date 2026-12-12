"""Add owner-scoped safe zones and deduplicated geofence alerts."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from geoalchemy2 import Geography

revision = "0010_owner_geofencing"
down_revision = "0009_realtime_location_events"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "safe_zones",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("device_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("devices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ownership_epoch", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("center", Geography(geometry_type="POINT", srid=4326), nullable=False),
        sa.Column("radius_m", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notify_entry", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notify_exit", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("last_state", sa.String(8), nullable=False, server_default="unknown"),
        sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("radius_m >= 100 AND radius_m <= 50000", name="ck_safe_zones_radius_bounds"),
        sa.CheckConstraint("last_state IN ('unknown', 'inside', 'outside')", name="ck_safe_zones_last_state"),
    )
    op.create_index("ix_safe_zones_owner_id", "safe_zones", ["owner_id"])
    op.create_index("ix_safe_zones_device_id", "safe_zones", ["device_id"])
    op.create_index("ix_safe_zones_device_owner_epoch_enabled", "safe_zones", ["device_id", "owner_id", "ownership_epoch", "enabled"])
    op.create_index("idx_safe_zones_center_gist", "safe_zones", ["center"], postgresql_using="gist")

    op.create_table(
        "geofence_alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("zone_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("safe_zones.id", ondelete="CASCADE"), nullable=False),
        sa.Column("device_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("devices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ownership_epoch", sa.Integer(), nullable=False),
        sa.Column("location_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("transition", sa.String(8), nullable=False),
        sa.Column("distance_m", sa.Float(), nullable=False),
        sa.Column("accuracy_m", sa.Float(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("zone_id", "location_id", "transition", name="uq_geofence_alert_zone_location_transition"),
        sa.CheckConstraint("transition IN ('entry', 'exit')", name="ck_geofence_alerts_transition"),
        sa.CheckConstraint("distance_m >= 0 AND accuracy_m >= 0", name="ck_geofence_alerts_measurements"),
    )
    op.create_index("ix_geofence_alerts_zone_id", "geofence_alerts", ["zone_id"])
    op.create_index("ix_geofence_alerts_device_id", "geofence_alerts", ["device_id"])
    op.create_index("ix_geofence_alerts_owner_id", "geofence_alerts", ["owner_id"])
    op.create_index("ix_geofence_alerts_location_id", "geofence_alerts", ["location_id"])
    op.create_index("ix_geofence_alerts_device_epoch_occurred", "geofence_alerts", ["device_id", "ownership_epoch", "occurred_at"])

    op.add_column("notifications", sa.Column("source_event_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("geofence_alerts.id", ondelete="CASCADE"), nullable=True))
    op.create_unique_constraint("uq_notifications_source_event", "notifications", ["source_event_id"])


def downgrade():
    op.drop_constraint("uq_notifications_source_event", "notifications", type_="unique")
    op.drop_column("notifications", "source_event_id")
    op.drop_index("ix_geofence_alerts_device_epoch_occurred", table_name="geofence_alerts")
    op.drop_index("ix_geofence_alerts_location_id", table_name="geofence_alerts")
    op.drop_index("ix_geofence_alerts_owner_id", table_name="geofence_alerts")
    op.drop_index("ix_geofence_alerts_device_id", table_name="geofence_alerts")
    op.drop_index("ix_geofence_alerts_zone_id", table_name="geofence_alerts")
    op.drop_table("geofence_alerts")
    op.drop_index("idx_safe_zones_center_gist", table_name="safe_zones")
    op.drop_index("ix_safe_zones_device_owner_epoch_enabled", table_name="safe_zones")
    op.drop_index("ix_safe_zones_device_id", table_name="safe_zones")
    op.drop_index("ix_safe_zones_owner_id", table_name="safe_zones")
    op.drop_table("safe_zones")
