"""Add owner-scoped, expiring remote recovery commands and push registrations."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0011_remote_recovery_commands"
down_revision = "0010_owner_geofencing"
branch_labels = None
depends_on = None


def _inspector():
    return sa.inspect(op.get_bind())


def _ensure_index(table, name, columns):
    indexes = {index["name"] for index in _inspector().get_indexes(table)}
    if name not in indexes:
        op.create_index(name, table, columns)


def _require_columns(table, expected):
    actual = {column["name"] for column in _inspector().get_columns(table)}
    missing = expected - actual
    if missing:
        raise RuntimeError(f"Existing {table} table is incomplete; missing columns: {', '.join(sorted(missing))}")


def upgrade():
    inspector = _inspector()
    if not inspector.has_table("push_registrations"):
        op.create_table(
            "push_registrations",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("device_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("devices.id", ondelete="CASCADE"), nullable=False),
            sa.Column("installation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("device_installations.id", ondelete="CASCADE"), nullable=False),
            sa.Column("ownership_epoch", sa.Integer(), nullable=False),
            sa.Column("provider", sa.String(8), nullable=False),
            sa.Column("token_hash", sa.String(64), nullable=False),
            sa.Column("token_encrypted", sa.Text(), nullable=False),
            sa.Column("status", sa.String(12), nullable=False, server_default="active"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("token_hash", name="uq_push_registration_token_hash"),
            sa.CheckConstraint("provider IN ('fcm','apns')", name="ck_push_registration_provider"),
            sa.CheckConstraint("status IN ('active','revoked')", name="ck_push_registration_status"),
        )
    _require_columns("push_registrations", {"id", "owner_id", "device_id", "installation_id", "ownership_epoch", "provider", "token_hash", "token_encrypted", "status", "created_at", "updated_at"})
    _ensure_index("push_registrations", "ix_push_registrations_owner_id", ["owner_id"])
    _ensure_index("push_registrations", "ix_push_registrations_device_id", ["device_id"])
    _ensure_index("push_registrations", "ix_push_registrations_installation_id", ["installation_id"])
    _ensure_index("push_registrations", "ix_push_registration_target", ["installation_id", "ownership_epoch", "provider", "status"])

    if not _inspector().has_table("remote_commands"):
        op.create_table(
            "remote_commands",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("device_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("devices.id", ondelete="CASCADE"), nullable=False),
            sa.Column("installation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("device_installations.id", ondelete="CASCADE"), nullable=False),
            sa.Column("ownership_epoch", sa.Integer(), nullable=False),
            sa.Column("action", sa.String(32), nullable=False),
            sa.Column("payload_encrypted", sa.Text(), nullable=False),
            sa.Column("request_hash", sa.String(64), nullable=False),
            sa.Column("idempotency_key", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("status", sa.String(12), nullable=False, server_default="pending"),
            sa.Column("push_state", sa.String(16), nullable=False, server_default="not_configured"),
            sa.Column("push_attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("push_next_attempt_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("failure_code", sa.String(40), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.UniqueConstraint("owner_id", "idempotency_key", name="uq_remote_command_owner_idempotency"),
            sa.CheckConstraint("action IN ('ring','stop_ringing','lost_mode_enable','lost_mode_disable','lost_contact_message','request_location','complete_recovery')", name="ck_remote_commands_action"),
            sa.CheckConstraint("status IN ('pending','delivered','executed','failed','expired')", name="ck_remote_commands_status"),
            sa.CheckConstraint("push_state IN ('not_configured','pending','accepted','retry','disabled')", name="ck_remote_commands_push_state"),
            sa.CheckConstraint("push_attempts >= 0", name="ck_remote_commands_push_attempts"),
            sa.CheckConstraint("expires_at > created_at", name="ck_remote_commands_expiry_after_create"),
        )
    _require_columns("remote_commands", {"id", "owner_id", "device_id", "installation_id", "ownership_epoch", "action", "payload_encrypted", "request_hash", "idempotency_key", "status", "push_state", "push_attempts", "push_next_attempt_at", "failure_code", "created_at", "expires_at", "delivered_at", "completed_at"})
    _ensure_index("remote_commands", "ix_remote_commands_owner_id", ["owner_id"])
    _ensure_index("remote_commands", "ix_remote_commands_device_id", ["device_id"])
    _ensure_index("remote_commands", "ix_remote_commands_installation_id", ["installation_id"])
    _ensure_index("remote_commands", "ix_remote_commands_install_status_expiry", ["installation_id", "ownership_epoch", "status", "expires_at"])
    _ensure_index("remote_commands", "ix_remote_commands_owner_device_created", ["owner_id", "device_id", "created_at"])
    _ensure_index("remote_commands", "ix_remote_commands_push_due", ["status", "push_next_attempt_at"])

    if not _inspector().has_table("remote_command_events"):
        op.create_table(
            "remote_command_events",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("command_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("remote_commands.id", ondelete="CASCADE"), nullable=False),
            sa.Column("status", sa.String(12), nullable=False),
            sa.Column("actor", sa.String(8), nullable=False),
            sa.Column("failure_code", sa.String(40), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.CheckConstraint("status IN ('pending','delivered','executed','failed','expired')", name="ck_remote_command_events_status"),
            sa.CheckConstraint("actor IN ('owner','device','system')", name="ck_remote_command_events_actor"),
        )
    _require_columns("remote_command_events", {"id", "command_id", "status", "actor", "failure_code", "created_at"})
    _ensure_index("remote_command_events", "ix_remote_command_events_command_id", ["command_id"])
    _ensure_index("remote_command_events", "ix_remote_command_events_command_time", ["command_id", "created_at"])


def downgrade():
    op.drop_index("ix_remote_command_events_command_time", table_name="remote_command_events")
    op.drop_index("ix_remote_command_events_command_id", table_name="remote_command_events")
    op.drop_table("remote_command_events")
    op.drop_index("ix_remote_commands_push_due", table_name="remote_commands")
    op.drop_index("ix_remote_commands_owner_device_created", table_name="remote_commands")
    op.drop_index("ix_remote_commands_install_status_expiry", table_name="remote_commands")
    op.drop_index("ix_remote_commands_installation_id", table_name="remote_commands")
    op.drop_index("ix_remote_commands_device_id", table_name="remote_commands")
    op.drop_index("ix_remote_commands_owner_id", table_name="remote_commands")
    op.drop_table("remote_commands")
    op.drop_index("ix_push_registration_target", table_name="push_registrations")
    op.drop_index("ix_push_registrations_installation_id", table_name="push_registrations")
    op.drop_index("ix_push_registrations_device_id", table_name="push_registrations")
    op.drop_index("ix_push_registrations_owner_id", table_name="push_registrations")
    op.drop_table("push_registrations")
