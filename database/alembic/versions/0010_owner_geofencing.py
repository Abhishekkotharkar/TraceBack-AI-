"""Add owner-scoped safe zones and deduplicated geofence alerts."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from geoalchemy2 import Geography

revision = "0010_owner_geofencing"
down_revision = "0009_realtime_location_events"
branch_labels = None
depends_on = None


def _inspector():
    return sa.inspect(op.get_bind())


def _ensure_index(table, name, columns, **kwargs):
    indexes = {index["name"] for index in _inspector().get_indexes(table)}
    if name not in indexes:
        op.create_index(name, table, columns, **kwargs)


def _require_columns(table, expected):
    actual = {column["name"] for column in _inspector().get_columns(table)}
    missing = expected - actual
    if missing:
        raise RuntimeError(f"Existing {table} table is incomplete; missing columns: {', '.join(sorted(missing))}")


def upgrade():
    inspector = _inspector()
    if not inspector.has_table("safe_zones"):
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
    _require_columns("safe_zones", {"id", "owner_id", "device_id", "ownership_epoch", "name", "center", "radius_m", "enabled", "notify_entry", "notify_exit", "last_state", "last_observed_at", "created_at", "updated_at"})
    _ensure_index("safe_zones", "ix_safe_zones_owner_id", ["owner_id"])
    _ensure_index("safe_zones", "ix_safe_zones_device_id", ["device_id"])
    _ensure_index("safe_zones", "ix_safe_zones_device_owner_epoch_enabled", ["device_id", "owner_id", "ownership_epoch", "enabled"])
    _ensure_index("safe_zones", "idx_safe_zones_center_gist", ["center"], postgresql_using="gist")

    if not _inspector().has_table("geofence_alerts"):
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
    _require_columns("geofence_alerts", {"id", "zone_id", "device_id", "owner_id", "ownership_epoch", "location_id", "transition", "distance_m", "accuracy_m", "observed_at", "occurred_at"})
    _ensure_index("geofence_alerts", "ix_geofence_alerts_zone_id", ["zone_id"])
    _ensure_index("geofence_alerts", "ix_geofence_alerts_device_id", ["device_id"])
    _ensure_index("geofence_alerts", "ix_geofence_alerts_owner_id", ["owner_id"])
    _ensure_index("geofence_alerts", "ix_geofence_alerts_location_id", ["location_id"])
    _ensure_index("geofence_alerts", "ix_geofence_alerts_device_epoch_occurred", ["device_id", "ownership_epoch", "occurred_at"])

    notification_columns = {column["name"] for column in _inspector().get_columns("notifications")}
    if "source_event_id" not in notification_columns:
        op.add_column("notifications", sa.Column("source_event_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("geofence_alerts.id", ondelete="CASCADE"), nullable=True))
    notification_constraints = {constraint["name"] for constraint in _inspector().get_unique_constraints("notifications")}
    if "uq_notifications_source_event" not in notification_constraints:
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
