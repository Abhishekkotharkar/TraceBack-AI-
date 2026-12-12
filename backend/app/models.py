import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, SmallInteger, String, Text, UniqueConstraint, func, Index, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import Float

def now(): return datetime.now(timezone.utc)
class Base(DeclarativeBase): pass

class User(Base):
    __tablename__="users"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    display_name: Mapped[str|None]=mapped_column(String(100),nullable=True)
    unverified_phone: Mapped[str|None]=mapped_column(String(16),nullable=True)
    status: Mapped[str]=mapped_column(String(24),default="active")
    location_history_retention_days: Mapped[int]=mapped_column(SmallInteger,default=7,server_default="7",nullable=False)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
    credentials: Mapped[list["UserCredential"]]=relationship(back_populates="user",cascade="all, delete-orphan")
class UserCredential(Base):
    __tablename__="user_credentials"
    __table_args__=(UniqueConstraint("kind","subject",name="uq_credential_kind_subject"),)
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"))
    kind: Mapped[str]=mapped_column(String(24))
    subject: Mapped[str]=mapped_column(String(255),index=True)
    verified_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    user: Mapped[User]=relationship(back_populates="credentials")
class UserSession(Base):
    __tablename__="user_sessions"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    family_id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),default=uuid.uuid4,index=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
    refresh_hash: Mapped[str]=mapped_column(String(64),unique=True)
    access_hash: Mapped[str]=mapped_column(String(64),unique=True,index=True)
    csrf_hash: Mapped[str|None]=mapped_column(String(64))
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    rotated_to: Mapped[uuid.UUID|None]=mapped_column(UUID(as_uuid=True))
    mfa_verified_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class UserRole(Base):
    __tablename__="user_roles"
    __table_args__=(
        UniqueConstraint("user_id","role",name="uq_user_role"),
        Index("uq_single_administrator", "role", unique=True, postgresql_where=text("role = 'admin'")),
    )
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    role: Mapped[str]=mapped_column(String(32))
class MfaFactor(Base):
    __tablename__="mfa_factors"
    __table_args__=(UniqueConstraint("user_id",name="uq_mfa_factor_user"),)
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    secret_encrypted: Mapped[str]=mapped_column(Text)
    confirmed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    enrollment_expires_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    last_totp_counter: Mapped[int|None]=mapped_column(Integer)
class SecurityNonce(Base):
    __tablename__="security_nonces"
    nonce: Mapped[str]=mapped_column(String(128),primary_key=True)
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
class Device(Base):
    __tablename__="devices"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    label: Mapped[str]=mapped_column(String(80))
    platform: Mapped[str]=mapped_column(String(16))
    hardware_info_encrypted: Mapped[str]=mapped_column(Text)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class DevicePassport(Base):
    __tablename__="device_passports"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),unique=True)
    evidence_level: Mapped[str]=mapped_column(String(24),default="self_declared")
    status: Mapped[str]=mapped_column(String(24),default="registered")
class DeviceOwnership(Base):
    __tablename__="device_ownerships"
    __table_args__=(Index("uq_device_current_owner", "device_id", unique=True, postgresql_where=text("ended_at IS NULL")),)
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    epoch: Mapped[int]=mapped_column(Integer,default=1)
    started_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
    ended_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class DeviceInstallation(Base):
    __tablename__="device_installations"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    ownership_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("device_ownerships.id",ondelete="CASCADE"))
    status: Mapped[str]=mapped_column(String(20),default="active")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class DeviceKey(Base):
    __tablename__="device_keys"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    installation_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("device_installations.id",ondelete="CASCADE"),index=True)
    public_key: Mapped[str]=mapped_column(Text)
    fingerprint: Mapped[str]=mapped_column(String(64),unique=True,index=True)
    status: Mapped[str]=mapped_column(String(20),default="active")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class EnrollmentChallenge(Base):
    __tablename__="enrollment_challenges"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    installation_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("device_installations.id",ondelete="CASCADE"),index=True)
    challenge: Mapped[str]=mapped_column(String(128),unique=True)
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class DeviceCapability(Base):
    __tablename__="device_capabilities"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    name: Mapped[str]=mapped_column(String(64))
    enabled: Mapped[bool]=mapped_column(Boolean,default=False)
class DevicePermission(Base):
    __tablename__="device_permissions"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    installation_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("device_installations.id",ondelete="CASCADE"),index=True)
    purpose: Mapped[str]=mapped_column(String(64))
    granted_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class HardwareIdentifier(Base):
    __table_args__=(UniqueConstraint("device_id","kind","value_hash",name="uq_hardware_identifier_hash"),)
    __tablename__="hardware_identifiers"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    kind: Mapped[str]=mapped_column(String(16))
    value_masked: Mapped[str]=mapped_column(String(32))
    value_encrypted: Mapped[str|None]=mapped_column(Text,nullable=True)
    value_hash: Mapped[str|None]=mapped_column(String(64),index=True)
    source: Mapped[str]=mapped_column(String(32))
class OwnershipTransfer(Base):
    __tablename__="ownership_transfers"
    __table_args__=(UniqueConstraint("invite_hash",name="uq_ownership_transfers_invite_hash"),)
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    seller_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id"))
    buyer_id: Mapped[uuid.UUID|None]=mapped_column(ForeignKey("users.id"),nullable=True,index=True)
    source_epoch: Mapped[int|None]=mapped_column(Integer,nullable=True)
    target_epoch: Mapped[int|None]=mapped_column(Integer,nullable=True)
    buyer_phone_hash: Mapped[str|None]=mapped_column(String(64),nullable=True)
    method: Mapped[str]=mapped_column(String(24),default="sale")
    invite_hash: Mapped[str|None]=mapped_column(String(64),nullable=True)
    possession_challenge: Mapped[str|None]=mapped_column(String(128),nullable=True)
    state: Mapped[str]=mapped_column(String(24),default="pending")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
    expires_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True),index=True,nullable=True)
    accepted_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class OwnershipDispute(Base):
    __tablename__="ownership_disputes"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    reporter_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id"))
    reason: Mapped[str]=mapped_column(Text)
    state: Mapped[str]=mapped_column(String(24),default="open",index=True)
    resolution: Mapped[str|None]=mapped_column(Text)
    resolved_by: Mapped[uuid.UUID|None]=mapped_column(ForeignKey("users.id"),nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class RetailerVerificationToken(Base):
    __tablename__="retailer_verification_tokens"
    __table_args__=(UniqueConstraint("token_hash",name="uq_retailer_verification_token_hash"),)
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    ownership_epoch: Mapped[int]=mapped_column(Integer)
    token_hash: Mapped[str]=mapped_column(String(64))
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),index=True)
    consumed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class OwnershipEvidence(Base):
    __tablename__="ownership_evidence"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    ownership_epoch: Mapped[int]=mapped_column(Integer)
    document_type: Mapped[str]=mapped_column(String(32))
    owner_statement_encrypted: Mapped[str]=mapped_column(Text)
    status: Mapped[str]=mapped_column(String(24),default="pending",index=True)
    review_reference_encrypted: Mapped[str|None]=mapped_column(Text,nullable=True)
    review_note_encrypted: Mapped[str|None]=mapped_column(Text,nullable=True)
    submitted_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
    reviewed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    reviewer_id: Mapped[uuid.UUID|None]=mapped_column(ForeignKey("users.id"),nullable=True)
class Location(Base):
    __tablename__="locations"
    __table_args__=(UniqueConstraint("installation_id", "client_event_id", name="uq_location_installation_event"), Index("ix_locations_device_observed", "device_id", "observed_at"), Index("ix_locations_device_epoch_observed", "device_id", "ownership_epoch", "observed_at"), Index("idx_locations_point_gist", "point", postgresql_using="gist"))
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    # SRID 4326 geography enables distance queries while database storage encryption
    # and strict owner authorization protect sensitive coordinates.
    point: Mapped[object]=mapped_column(__import__("geoalchemy2").Geography(geometry_type="POINT", srid=4326, spatial_index=False), nullable=False)
    observed_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),index=True)
    received_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
    accuracy_m: Mapped[float]=mapped_column(Float)
    source: Mapped[str]=mapped_column(String(24),default="fused")
    installation_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("device_installations.id",ondelete="CASCADE"),index=True)
    ownership_epoch: Mapped[int]=mapped_column(Integer)
    client_event_id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),default=uuid.uuid4,nullable=False)
class LocationEvent(Base):
    __tablename__="location_events"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    event_type: Mapped[str]=mapped_column(String(32))
    occurred_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class DeviceTelemetry(Base):
    __tablename__="device_telemetry"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    installation_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("device_installations.id",ondelete="CASCADE"),index=True)
    ownership_epoch: Mapped[int]=mapped_column(Integer)
    battery_percent: Mapped[int|None]=mapped_column(Integer)
    charging: Mapped[bool|None]=mapped_column(Boolean)
    network_type: Mapped[str]=mapped_column(String(16),default="unknown")
    observed_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),index=True)
    received_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class OfflineSighting(Base):
    __tablename__="offline_sightings"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    ciphertext: Mapped[str]=mapped_column(Text)
    received_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class LostDeviceCase(Base):
    __tablename__="lost_device_cases"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id"))
    state: Mapped[str]=mapped_column(String(24),default="open")
class RecoveryEvent(Base):
    __tablename__="recovery_events"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    case_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("lost_device_cases.id",ondelete="CASCADE"),index=True)
    kind: Mapped[str]=mapped_column(String(48))
    details: Mapped[str]=mapped_column(Text,default="")
class RetailerAccount(Base):
    __tablename__="retailer_accounts"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id"),unique=True)
    business_name: Mapped[str]=mapped_column(String(120))
    status: Mapped[str]=mapped_column(String(24),default="pending")
    verified_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class TrustedContact(Base):
    __tablename__="trusted_contacts"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    contact: Mapped[str]=mapped_column(String(255))
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
class TrustedContactGrant(Base):
    __tablename__="trusted_contact_grants"
    __table_args__=(UniqueConstraint("owner_id","contact_user_id",name="uq_trusted_contact_grant_pair"),)
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    contact_user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    scope: Mapped[str]=mapped_column(String(24),default="rescue")
    status: Mapped[str]=mapped_column(String(24),default="invited",index=True)
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),index=True)
    accepted_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class EmergencyRescueShare(Base):
    __tablename__="emergency_rescue_shares"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    contact_user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    contact_grant_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("trusted_contact_grants.id",ondelete="CASCADE"),index=True)
    ownership_epoch: Mapped[int]=mapped_column(Integer)
    snapshot_encrypted: Mapped[str]=mapped_column(Text)
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),index=True)
    revoked_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    first_read_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class ProtectionPreference(Base):
    __tablename__="protection_preferences"
    __table_args__=(UniqueConstraint("owner_id","device_id",name="uq_protection_preference_owner_device"),)
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    ownership_epoch: Mapped[int]=mapped_column(Integer)
    separation_enabled: Mapped[bool]=mapped_column(Boolean,default=False)
    travel_guard_enabled: Mapped[bool]=mapped_column(Boolean,default=False)
    battery_alert_threshold: Mapped[int]=mapped_column(Integer,default=15)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now())
class SafeZone(Base):
    __tablename__="safe_zones"
    __table_args__=(Index("ix_safe_zones_device_owner_epoch_enabled","device_id","owner_id","ownership_epoch","enabled"),Index("idx_safe_zones_center_gist","center",postgresql_using="gist"),CheckConstraint("radius_m >= 100 AND radius_m <= 50000",name="ck_safe_zones_radius_bounds"),CheckConstraint("last_state IN ('unknown', 'inside', 'outside')",name="ck_safe_zones_last_state"))
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    ownership_epoch: Mapped[int]=mapped_column(Integer)
    name: Mapped[str]=mapped_column(String(64))
    center: Mapped[object]=mapped_column(__import__("geoalchemy2").Geography(geometry_type="POINT",srid=4326,spatial_index=False),nullable=False)
    radius_m: Mapped[int]=mapped_column(Integer)
    enabled: Mapped[bool]=mapped_column(Boolean,default=True,server_default="true")
    notify_entry: Mapped[bool]=mapped_column(Boolean,default=True,server_default="true")
    notify_exit: Mapped[bool]=mapped_column(Boolean,default=True,server_default="true")
    last_state: Mapped[str]=mapped_column(String(8),default="unknown",server_default="unknown")
    last_observed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now())
class GeofenceAlert(Base):
    __tablename__="geofence_alerts"
    __table_args__=(UniqueConstraint("zone_id","location_id","transition",name="uq_geofence_alert_zone_location_transition"),Index("ix_geofence_alerts_device_epoch_occurred","device_id","ownership_epoch","occurred_at"),CheckConstraint("transition IN ('entry', 'exit')",name="ck_geofence_alerts_transition"),CheckConstraint("distance_m >= 0 AND accuracy_m >= 0",name="ck_geofence_alerts_measurements"))
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    zone_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("safe_zones.id",ondelete="CASCADE"),index=True)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    ownership_epoch: Mapped[int]=mapped_column(Integer)
    location_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("locations.id",ondelete="CASCADE"),index=True)
    transition: Mapped[str]=mapped_column(String(8))
    distance_m: Mapped[float]=mapped_column(Float)
    accuracy_m: Mapped[float]=mapped_column(Float)
    observed_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    occurred_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class Notification(Base):
    __tablename__="notifications"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    kind: Mapped[str]=mapped_column(String(48))
    source_event_id: Mapped[uuid.UUID|None]=mapped_column(ForeignKey("geofence_alerts.id",ondelete="CASCADE"),unique=True,nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class PushRegistration(Base):
    __tablename__="push_registrations"
    __table_args__=(UniqueConstraint("token_hash",name="uq_push_registration_token_hash"),Index("ix_push_registration_target","installation_id","ownership_epoch","provider","status"),CheckConstraint("provider IN ('fcm','apns')",name="ck_push_registration_provider"),CheckConstraint("status IN ('active','revoked')",name="ck_push_registration_status"))
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    installation_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("device_installations.id",ondelete="CASCADE"),index=True)
    ownership_epoch: Mapped[int]=mapped_column(Integer)
    provider: Mapped[str]=mapped_column(String(8))
    token_hash: Mapped[str]=mapped_column(String(64))
    token_encrypted: Mapped[str]=mapped_column(Text)
    status: Mapped[str]=mapped_column(String(12),default="active",server_default="active")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now())
class RemoteCommand(Base):
    __tablename__="remote_commands"
    __table_args__=(
        UniqueConstraint("owner_id","idempotency_key",name="uq_remote_command_owner_idempotency"),
        Index("ix_remote_commands_install_status_expiry","installation_id","ownership_epoch","status","expires_at"),
        Index("ix_remote_commands_owner_device_created","owner_id","device_id","created_at"),
        Index("ix_remote_commands_push_due","status","push_next_attempt_at"),
        CheckConstraint("action IN ('ring','stop_ringing','lost_mode_enable','lost_mode_disable','lost_contact_message','request_location','complete_recovery')",name="ck_remote_commands_action"),
        CheckConstraint("status IN ('pending','delivered','executed','failed','expired')",name="ck_remote_commands_status"),
        CheckConstraint("push_state IN ('not_configured','pending','accepted','retry','disabled')",name="ck_remote_commands_push_state"),
        CheckConstraint("expires_at > created_at",name="ck_remote_commands_expiry_after_create"),
    )
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    installation_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("device_installations.id",ondelete="CASCADE"),index=True)
    ownership_epoch: Mapped[int]=mapped_column(Integer)
    action: Mapped[str]=mapped_column(String(32))
    payload_encrypted: Mapped[str]=mapped_column(Text)
    request_hash: Mapped[str]=mapped_column(String(64))
    idempotency_key: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True))
    status: Mapped[str]=mapped_column(String(12),default="pending",server_default="pending")
    push_state: Mapped[str]=mapped_column(String(16),default="not_configured",server_default="not_configured")
    push_attempts: Mapped[int]=mapped_column(Integer,default=0,server_default="0")
    push_next_attempt_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    failure_code: Mapped[str|None]=mapped_column(String(40),nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    completed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
class RemoteCommandEvent(Base):
    __tablename__="remote_command_events"
    __table_args__=(Index("ix_remote_command_events_command_time","command_id","created_at"),CheckConstraint("status IN ('pending','delivered','executed','failed','expired')",name="ck_remote_command_events_status"),CheckConstraint("actor IN ('owner','device','system')",name="ck_remote_command_events_actor"))
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    command_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("remote_commands.id",ondelete="CASCADE"),index=True)
    status: Mapped[str]=mapped_column(String(12))
    actor: Mapped[str]=mapped_column(String(8))
    failure_code: Mapped[str|None]=mapped_column(String(40),nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class ApiAuditLog(Base):
    __tablename__="api_audit_logs"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    request_id: Mapped[str]=mapped_column(String(64),index=True)
    action: Mapped[str]=mapped_column(String(96))
    actor_id: Mapped[uuid.UUID|None]=mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class SecurityEvent(Base):
    __tablename__="security_events"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    event_type: Mapped[str]=mapped_column(String(64))
    subject_hash: Mapped[str]=mapped_column(String(64),index=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class ConsentRecord(Base):
    __tablename__="consent_records"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    purpose: Mapped[str]=mapped_column(String(64))
    granted_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class EnterpriseEnrollment(Base):
    __tablename__="enterprise_enrollments"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    device_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("devices.id",ondelete="CASCADE"),index=True)
    tenant_ref: Mapped[str]=mapped_column(String(120))
    mode: Mapped[str]=mapped_column(String(32))
    verified_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class OtpChallenge(Base):
    __tablename__="otp_challenges"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    phone: Mapped[str]=mapped_column(String(16),index=True)
    code_hash: Mapped[str]=mapped_column(String(64))
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    attempts: Mapped[int]=mapped_column(Integer,default=0)
    consumed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class RecoveryCode(Base):
    __tablename__="recovery_codes"
    id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
    user_id: Mapped[uuid.UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    code_hash: Mapped[str]=mapped_column(String(64),unique=True)
    consumed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
