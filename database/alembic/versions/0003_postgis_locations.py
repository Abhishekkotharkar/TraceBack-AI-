"""PostGIS history, installation ownership metadata and device telemetry."""
from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geography
revision="0003_postgis_locations"
down_revision="0002_encrypted_identifier"
branch_labels=None
depends_on=None

def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    inspector=sa.inspect(op.get_bind())
    columns={column["name"]:column for column in inspector.get_columns("locations")}
    if "geography" not in str(columns["point"]["type"]).lower():
        op.execute("ALTER TABLE locations ALTER COLUMN point TYPE geography(POINT,4326) USING CASE WHEN point ~ '^-?[0-9.]+,-?[0-9.]+$' THEN ST_SetSRID(ST_MakePoint(split_part(point, ',', 1)::float, split_part(point, ',', 2)::float), 4326)::geography ELSE NULL END")
    if not isinstance(columns["accuracy_m"]["type"],sa.Float):
        op.alter_column("locations","accuracy_m",type_=sa.Float(),existing_type=columns["accuracy_m"]["type"])
    additions=[
        sa.Column("received_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
        sa.Column("source",sa.String(24),server_default="fused",nullable=False),
        sa.Column("installation_id",sa.UUID(),sa.ForeignKey("device_installations.id",ondelete="CASCADE"),nullable=True),
        sa.Column("ownership_epoch",sa.Integer(),nullable=True),
    ]
    for column in additions:
        if column.name not in columns: op.add_column("locations",column)
    indexes={index["name"] for index in sa.inspect(op.get_bind()).get_indexes("locations")}
    if "ix_locations_device_observed" not in indexes: op.create_index("ix_locations_device_observed","locations",["device_id","observed_at"])
    if not sa.inspect(op.get_bind()).has_table("device_telemetry"):
        op.create_table("device_telemetry",
            sa.Column("id",sa.UUID(),primary_key=True),
            sa.Column("device_id",sa.UUID(),sa.ForeignKey("devices.id",ondelete="CASCADE"),nullable=False),
            sa.Column("installation_id",sa.UUID(),sa.ForeignKey("device_installations.id",ondelete="CASCADE"),nullable=False),
            sa.Column("ownership_epoch",sa.Integer(),nullable=False),sa.Column("battery_percent",sa.Integer()),sa.Column("charging",sa.Boolean()),
            sa.Column("network_type",sa.String(16),server_default="unknown",nullable=False),sa.Column("observed_at",sa.DateTime(timezone=True),nullable=False),
            sa.Column("received_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))
    indexes={index["name"] for index in sa.inspect(op.get_bind()).get_indexes("device_telemetry")}
    for name,columns in (("ix_device_telemetry_device_id",["device_id"]),("ix_device_telemetry_installation_id",["installation_id"]),("ix_device_telemetry_observed_at",["observed_at"])):
        if name not in indexes: op.create_index(name,"device_telemetry",columns)

def downgrade():
    op.drop_table("device_telemetry")
    op.drop_index("ix_locations_device_observed",table_name="locations")
    with op.batch_alter_table("locations") as b:
        b.drop_column("ownership_epoch");b.drop_column("installation_id");b.drop_column("source");b.drop_column("received_at")
        b.alter_column("accuracy_m",type_=sa.Integer(),existing_type=sa.Float())
    op.execute("ALTER TABLE locations ALTER COLUMN point TYPE text USING ST_X(point::geometry)::text || ',' || ST_Y(point::geometry)::text")
