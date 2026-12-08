"""Owner-scoped trusted contact, rescue share and protection preferences."""
from alembic import op
import sqlalchemy as sa

revision = "0005_smart_security_rescue"
down_revision = "0004_imei_ownership_lifecycle"
branch_labels = None
depends_on = None


def _create_table_if_missing(name, *items):
    if not sa.inspect(op.get_bind()).has_table(name):
        op.create_table(name, *items)


def _index(name, table, columns, unique=False):
    if name not in {item["name"] for item in sa.inspect(op.get_bind()).get_indexes(table)}:
        op.create_index(name, table, columns, unique=unique)


def upgrade():
    _create_table_if_missing(
        "trusted_contact_grants",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("owner_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("contact_user_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scope", sa.String(24), server_default="rescue", nullable=False),
        sa.Column("status", sa.String(24), server_default="invited", nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("owner_id", "contact_user_id", name="uq_trusted_contact_grant_pair"),
    )
    _create_table_if_missing(
        "emergency_rescue_shares",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("owner_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("contact_user_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("device_id", sa.UUID(), sa.ForeignKey("devices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("contact_grant_id", sa.UUID(), sa.ForeignKey("trusted_contact_grants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ownership_epoch", sa.Integer(), nullable=False),
        sa.Column("snapshot_encrypted", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("first_read_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    _create_table_if_missing(
        "protection_preferences",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("owner_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("device_id", sa.UUID(), sa.ForeignKey("devices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ownership_epoch", sa.Integer(), nullable=False),
        sa.Column("separation_enabled", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("travel_guard_enabled", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("battery_alert_threshold", sa.Integer(), server_default="15", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("owner_id", "device_id", name="uq_protection_preference_owner_device"),
    )
    for name, table, columns in (
        ("ix_trusted_contact_grants_owner_id", "trusted_contact_grants", ["owner_id"]),
        ("ix_trusted_contact_grants_contact_user_id", "trusted_contact_grants", ["contact_user_id"]),
        ("ix_trusted_contact_grants_status", "trusted_contact_grants", ["status"]),
        ("ix_trusted_contact_grants_expires_at", "trusted_contact_grants", ["expires_at"]),
        ("ix_emergency_rescue_shares_owner_id", "emergency_rescue_shares", ["owner_id"]),
        ("ix_emergency_rescue_shares_contact_user_id", "emergency_rescue_shares", ["contact_user_id"]),
        ("ix_emergency_rescue_shares_device_id", "emergency_rescue_shares", ["device_id"]),
        ("ix_emergency_rescue_shares_contact_grant_id", "emergency_rescue_shares", ["contact_grant_id"]),
        ("ix_emergency_rescue_shares_expires_at", "emergency_rescue_shares", ["expires_at"]),
        ("ix_protection_preferences_owner_id", "protection_preferences", ["owner_id"]),
        ("ix_protection_preferences_device_id", "protection_preferences", ["device_id"]),
    ):
        _index(name, table, columns)


def downgrade():
    op.drop_table("emergency_rescue_shares")
    op.drop_table("protection_preferences")
    op.drop_table("trusted_contact_grants")
