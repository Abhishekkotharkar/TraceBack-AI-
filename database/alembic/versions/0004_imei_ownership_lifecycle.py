"""Add keyed IMEI matching, ownership transfer lifecycle and retailer checks."""
from alembic import op
import sqlalchemy as sa

revision = "0004_imei_ownership_lifecycle"
down_revision = "0003_postgis_locations"
branch_labels = None
depends_on = None


def _has_table(name):
    return sa.inspect(op.get_bind()).has_table(name)


def _columns(table):
    return {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table)}


def _add_column(table, column):
    if column.name not in _columns(table):
        op.add_column(table, column)


def _ensure_unique(table, name, columns):
    names = {item["name"] for item in sa.inspect(op.get_bind()).get_unique_constraints(table)}
    if name not in names:
        op.create_unique_constraint(name, table, columns)


def _ensure_index(table, name, columns):
    names = {item["name"] for item in sa.inspect(op.get_bind()).get_indexes(table)}
    if name not in names:
        op.create_index(name, table, columns)


def upgrade():
    # Idempotent guards support both historically migrated databases and the
    # repository's legacy initial migration, which creates from current metadata.
    _add_column("user_sessions", sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))

    _add_column("hardware_identifiers", sa.Column("value_hash", sa.String(64), nullable=True))
    _ensure_index("hardware_identifiers", "ix_hardware_identifiers_value_hash", ["value_hash"])
    _ensure_unique("hardware_identifiers", "uq_hardware_identifier_hash", ["device_id", "kind", "value_hash"])

    _add_column("mfa_factors", sa.Column("last_totp_counter", sa.Integer(), nullable=True))
    _add_column("mfa_factors", sa.Column("enrollment_expires_at", sa.DateTime(timezone=True), nullable=True))
    _ensure_unique("mfa_factors", "uq_mfa_factor_user", ["user_id"])

    transfer_columns = [
        sa.Column("buyer_id", sa.UUID(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("source_epoch", sa.Integer(), nullable=True),
        sa.Column("target_epoch", sa.Integer(), nullable=True),
        sa.Column("buyer_phone_hash", sa.String(64), nullable=True),
        sa.Column("method", sa.String(24), server_default="sale", nullable=False),
        sa.Column("invite_hash", sa.String(64), nullable=True),
        sa.Column("possession_challenge", sa.String(128), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    ]
    for column in transfer_columns:
        _add_column("ownership_transfers", column)
    _ensure_unique("ownership_transfers", "uq_ownership_transfers_invite_hash", ["invite_hash"])
    _ensure_index("ownership_transfers", "ix_ownership_transfers_buyer_id", ["buyer_id"])
    _ensure_index("ownership_transfers", "ix_ownership_transfers_expires_at", ["expires_at"])
    # Legacy placeholder transfers have no buyer consent or proof material.
    op.execute("UPDATE ownership_transfers SET state='cancelled' WHERE state='pending' AND invite_hash IS NULL")

    _add_column("ownership_disputes", sa.Column("state", sa.String(24), server_default="open", nullable=False))
    _add_column("ownership_disputes", sa.Column("resolution", sa.Text(), nullable=True))
    _add_column("ownership_disputes", sa.Column("resolved_by", sa.UUID(), sa.ForeignKey("users.id"), nullable=True))
    _add_column("ownership_disputes", sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    dispute_columns={column["name"]:column for column in sa.inspect(op.get_bind()).get_columns("ownership_disputes")}
    if str(dispute_columns["reason"]["type"]).lower()!="text":
        op.alter_column("ownership_disputes","reason",type_=sa.Text(),existing_type=dispute_columns["reason"]["type"],existing_nullable=False)
    if str(dispute_columns["resolution"]["type"]).lower()!="text":
        op.alter_column("ownership_disputes","resolution",type_=sa.Text(),existing_type=dispute_columns["resolution"]["type"],existing_nullable=True)
    from app.services import decrypt_device_metadata, encrypt_device_metadata
    bind=op.get_bind()
    for record in bind.execute(sa.text("SELECT id, reason, resolution FROM ownership_disputes")).mappings():
        updates={}
        for field in ("reason", "resolution"):
            value=record[field]
            if value:
                try:
                    decrypt_device_metadata(value)
                except Exception as exc:
                    if value.startswith("gAAAA"):
                        raise RuntimeError("Configured data key cannot decrypt an existing encrypted dispute field") from exc
                    updates[field]=encrypt_device_metadata(value)
        if updates:
            bind.execute(sa.text("UPDATE ownership_disputes SET reason=:reason, resolution=:resolution WHERE id=:id"),{"id":record["id"],"reason":updates.get("reason",record["reason"]),"resolution":updates.get("resolution",record["resolution"])})
    _ensure_index("ownership_disputes", "ix_ownership_disputes_state", ["state"])

    _add_column("retailer_accounts", sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True))
    if not _has_table("retailer_verification_tokens"):
        op.create_table(
            "retailer_verification_tokens",
            sa.Column("id", sa.UUID(), primary_key=True),
            sa.Column("device_id", sa.UUID(), sa.ForeignKey("devices.id", ondelete="CASCADE"), nullable=False),
            sa.Column("owner_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("ownership_epoch", sa.Integer(), nullable=False),
            sa.Column("token_hash", sa.String(64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.UniqueConstraint("token_hash", name="uq_retailer_verification_token_hash"),
        )
    _ensure_unique("retailer_verification_tokens", "uq_retailer_verification_token_hash", ["token_hash"])
    for name, columns in (("ix_retailer_verification_tokens_device_id",["device_id"]),("ix_retailer_verification_tokens_owner_id",["owner_id"]),("ix_retailer_verification_tokens_expires_at",["expires_at"])):
        _ensure_index("retailer_verification_tokens",name,columns)

    if not _has_table("ownership_evidence"):
        op.create_table(
            "ownership_evidence",
            sa.Column("id", sa.UUID(), primary_key=True),
            sa.Column("device_id", sa.UUID(), sa.ForeignKey("devices.id", ondelete="CASCADE"), nullable=False),
            sa.Column("owner_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("ownership_epoch", sa.Integer(), nullable=False),
            sa.Column("document_type", sa.String(32), nullable=False),
            sa.Column("owner_statement_encrypted", sa.Text(), nullable=False),
            sa.Column("status", sa.String(24), server_default="pending", nullable=False),
            sa.Column("review_reference_encrypted", sa.Text(), nullable=True),
            sa.Column("review_note_encrypted", sa.Text(), nullable=True),
            sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("reviewer_id", sa.UUID(), sa.ForeignKey("users.id"), nullable=True),
        )
    for name, columns in (("ix_ownership_evidence_device_id",["device_id"]),("ix_ownership_evidence_owner_id",["owner_id"]),("ix_ownership_evidence_status",["status"])):
        _ensure_index("ownership_evidence",name,columns)


def downgrade():
    op.drop_table("ownership_evidence")
    op.drop_table("retailer_verification_tokens")
    op.drop_column("retailer_accounts", "verified_at")
    op.drop_index("ix_ownership_disputes_state", table_name="ownership_disputes")
    op.drop_column("ownership_disputes", "created_at")
    op.drop_column("ownership_disputes", "resolved_by")
    op.drop_column("ownership_disputes", "resolution")
    op.drop_column("ownership_disputes", "state")
    for column in ("completed_at", "accepted_at", "expires_at", "possession_challenge", "invite_hash", "method", "buyer_phone_hash", "target_epoch", "source_epoch", "buyer_id"):
        op.drop_column("ownership_transfers", column)
    op.drop_constraint("uq_ownership_transfers_invite_hash", "ownership_transfers", type_="unique")
    op.drop_index("ix_ownership_transfers_expires_at", table_name="ownership_transfers")
    op.drop_index("ix_ownership_transfers_buyer_id", table_name="ownership_transfers")
    op.drop_constraint("uq_hardware_identifier_hash", "hardware_identifiers", type_="unique")
    op.drop_index("ix_hardware_identifiers_value_hash", table_name="hardware_identifiers")
    op.drop_column("hardware_identifiers", "value_hash")
    op.drop_constraint("uq_mfa_factor_user", "mfa_factors", type_="unique")
    op.drop_column("mfa_factors", "last_totp_counter")
    op.drop_column("mfa_factors", "enrollment_expires_at")
    op.drop_column("user_sessions", "created_at")
