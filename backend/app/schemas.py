import re
import base64
import json
from uuid import UUID, uuid4
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class OtpStart(BaseModel):
    phone: str
    @field_validator("phone")
    @classmethod
    def e164(cls,v):
        if not re.fullmatch(r"\+[1-9]\d{7,14}",v): raise ValueError("Use E.164 phone format")
        return v
class OtpVerify(BaseModel):
    challenge_id: UUID
    code: str=Field(pattern=r"^\d{6}$")
class RecoveryVerify(BaseModel):
    phone: str
    recovery_code: str=Field(min_length=12,max_length=64)
class DeviceCreate(BaseModel):
    label: str=Field(min_length=1,max_length=80)
    platform: str=Field(pattern=r"^(android|ios)$")
    public_key: str=Field(min_length=32,max_length=2048)
    hardware_info: dict=Field(default_factory=dict)
    @field_validator("public_key")
    @classmethod
    def key_shape(cls,v):
        try:
            raw=base64.b64decode(v,validate=True)
            if len(raw)!=65 or raw[0]!=4: raise ValueError("Expected a 65-byte uncompressed P-256 public key")
        except Exception as exc: raise ValueError("Public key must be a 65-byte base64 P-256 point") from exc
        return v
    @field_validator("hardware_info")
    @classmethod
    def allowed_hardware(cls,v):
        allowed={"manufacturer","model","brand","os_version","architecture","ram_bytes","storage_bytes","battery_percent","charging","network_type","platform_identifiers"}
        if set(v)-allowed: raise ValueError("Unsupported hardware field")
        for key in ("manufacturer","model","brand","os_version","architecture","network_type"):
            if key in v and (not isinstance(v[key],str) or len(v[key])>128): raise ValueError("Invalid hardware field")
        for key in ("ram_bytes","storage_bytes"):
            if key in v and (type(v[key]) is not int or v[key]<0): raise ValueError("Invalid numeric hardware field")
        if "battery_percent" in v and v["battery_percent"] is not None:
            if type(v["battery_percent"]) is not int or not 0<=v["battery_percent"]<=100: raise ValueError("Invalid battery percentage")
        if "charging" in v and v["charging"] is not None and type(v["charging"]) is not bool:
            raise ValueError("Invalid charging state")
        if "platform_identifiers" in v and not isinstance(v["platform_identifiers"],dict): raise ValueError("Invalid platform identifiers")
        if "platform_identifiers" in v:
            identifiers=v["platform_identifiers"]
            if set(identifiers)-{"android_id","ios_vendor_id","attestation_level"}: raise ValueError("Unsupported platform identifier")
            if any(not isinstance(value,str) or len(value)>256 for value in identifiers.values()): raise ValueError("Invalid platform identifier")
        if len(json.dumps(v,separators=(",",":"),ensure_ascii=True).encode("utf-8"))>4096: raise ValueError("Hardware metadata is too large")
        return v
class ConsentInput(BaseModel):
    purpose: str=Field(pattern=r"^(location|ble|notifications)$")
    granted: bool
class PermissionStateInput(BaseModel):
    purpose: Literal["location"]
    granted: bool
class LocationReport(BaseModel):
    # Optional for compatibility with already-installed clients. New clients
    # include and sign this stable id so queued retries are idempotent.
    event_id: UUID | None = None
    installation_id: UUID
    ownership_epoch: int = Field(ge=1)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    accuracy_m: float = Field(ge=0, le=100000, allow_inf_nan=False)
    observed_at: datetime
    battery_percent: int | None = Field(default=None, ge=0, le=100)
    charging: bool | None = None
    network_type: str = Field(default="unknown", pattern=r"^(unknown|offline|wifi|cellular|ethernet)$")
    signature: str = Field(min_length=80, max_length=256)

class LocationSocketTicketInput(BaseModel):
    device_id: UUID
class SafeZoneCreate(BaseModel):
    name: str = Field(min_length=1,max_length=64)
    latitude: float = Field(ge=-90,le=90,allow_inf_nan=False)
    longitude: float = Field(ge=-180,le=180,allow_inf_nan=False)
    radius_m: int = Field(ge=100,le=50000)
    enabled: bool = True
    notify_entry: bool = True
    notify_exit: bool = True
class SafeZoneUpdate(BaseModel):
    name: str = Field(min_length=1,max_length=64)
    latitude: float = Field(ge=-90,le=90,allow_inf_nan=False)
    longitude: float = Field(ge=-180,le=180,allow_inf_nan=False)
    radius_m: int = Field(ge=100,le=50000)
    enabled: bool
    notify_entry: bool
    notify_exit: bool
class RecoveryCaseCreate(BaseModel):
    report_type: str = Field(pattern=r"^(lost|stolen|reset_recovery|ownership_conflict)$")
    summary: str = Field(min_length=10,max_length=500)

class RecoveryAssistantInput(BaseModel):
    question: str = Field(min_length=2, max_length=800)
    use_local_ollama: bool = False
    include_incident_report: bool = False

class RemoteCommandInput(BaseModel):
    message: str | None = Field(default=None,min_length=1,max_length=160)
    action: Literal["ring","stop_ringing","lost_mode_enable","lost_mode_disable","lost_contact_message","request_location","complete_recovery"]
    expires_in_seconds: int = Field(default=300,ge=1,le=900)
    idempotency_key: UUID = Field(default_factory=uuid4)
    @field_validator("message")
    @classmethod
    def clean_message(cls,value):
        if value is None: return None
        cleaned=" ".join(value.split())
        if not cleaned: raise ValueError("Message cannot be empty")
        return cleaned
    @field_validator("action")
    @classmethod
    def validate_action_message(cls,value,info):
        message=info.data.get("message")
        if value=="lost_contact_message" and not message: raise ValueError("A contact message is required")
        if value!="lost_contact_message" and message is not None: raise ValueError("Message is allowed only for lost_contact_message")
        return value

class InstallationSignature(BaseModel):
    ownership_epoch: int = Field(ge=1)
    timestamp: int = Field(ge=1)
    nonce: str = Field(pattern=r"^[A-Za-z0-9_-]{22,128}$")
    signature: str = Field(min_length=80,max_length=256)

class RemoteCommandAcknowledgement(InstallationSignature):
    installation_id: UUID
    status: Literal["executed","failed"]
    failure_code: str | None = Field(default=None,pattern=r"^[a-z][a-z0-9_]{0,39}$")

class PushRegistrationInput(InstallationSignature):
    provider: Literal["fcm","apns"]
    token: str = Field(min_length=32,max_length=4096)

class EmailRegister(BaseModel):
    name: str | None = Field(default=None,min_length=1,max_length=100)
    phone: str | None = Field(default=None,pattern=r"^\+[1-9]\d{7,14}$")
    @field_validator("email")
    @classmethod
    def valid_email(cls,v):
        value=v.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",value): raise ValueError("Enter a valid email address")
        return value
    email: str=Field(max_length=254)
    password: str=Field(min_length=12,max_length=128)
class ProfileComplete(BaseModel):
    name: str=Field(min_length=1,max_length=100)
    email: str=Field(min_length=3,max_length=254)
    password: str=Field(min_length=12,max_length=128)
    @field_validator("name")
    @classmethod
    def clean_name(cls,v):
        value=" ".join(v.split())
        if not value: raise ValueError("Name is required")
        return value
    @field_validator("email")
    @classmethod
    def clean_email(cls,v):
        value=v.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",value): raise ValueError("Enter a valid email address")
        return value
class PasswordLogin(BaseModel):
    email: str=Field(max_length=254)
    password: str=Field(min_length=1,max_length=128)
class SessionOutput(BaseModel):
    user_id: UUID
    session_id: UUID
    access_token: str
    refresh_token: str
    token_type: str="bearer"
class UserOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    status: str
class DeviceOutput(BaseModel):
    traceback_device_id: UUID
    installation_id: UUID
    device_ownership_id: UUID
    enrollment_challenge_id: UUID
    challenge: str
    activation_state: str
    passport_evidence: str
class EnrollmentProof(BaseModel):
    challenge_id: UUID
    signature: str=Field(min_length=80,max_length=256)
class ManualImeiInput(BaseModel):
    imei: str=Field(pattern=r"^\d{15}$")
    @field_validator("imei")
    @classmethod
    def luhn_valid(cls,v):
        subtotal=0
        for index,char in enumerate(reversed(v[:-1])):
            digit=int(char)*(2 if index%2==0 else 1)
            subtotal+=digit-9 if digit>9 else digit
        if (subtotal+int(v[-1]))%10: raise ValueError("IMEI checksum is invalid")
        return v
class TotpCode(BaseModel):
    code: str=Field(pattern=r"^\d{6}$")
class OwnershipTransferCreate(BaseModel):
    buyer_phone: str=Field(pattern=r"^\+[1-9]\d{7,14}$")
    method: str=Field(pattern=r"^(sale|gift|second_hand)$")
class OwnershipTransferAccept(BaseModel):
    invitation_token: str=Field(min_length=40,max_length=128)
class OwnershipTransferComplete(BaseModel):
    transfer_id: UUID
    signature: str=Field(min_length=80,max_length=256)
class RetailerAccountCreate(BaseModel):
    business_name: str=Field(min_length=2,max_length=120)
class RetailerVerificationRequest(BaseModel):
    approved: bool
    reason: str=Field(min_length=10,max_length=240)
class RetailerDeviceCheck(BaseModel):
    token: str=Field(min_length=40,max_length=128)
    imei: str=Field(pattern=r"^\d{15}$")
    escalate: bool=False
    @field_validator("imei")
    @classmethod
    def luhn_valid(cls,v):
        subtotal=0
        for index,char in enumerate(reversed(v[:-1])):
            digit=int(char)*(2 if index%2==0 else 1)
            subtotal+=digit-9 if digit>9 else digit
        if (subtotal+int(v[-1]))%10: raise ValueError("IMEI checksum is invalid")
        return v
class DisputeResolution(BaseModel):
    resolution: str=Field(min_length=10,max_length=240)
class RecoveryCaseUpdate(BaseModel):
    state: str=Field(pattern=r"^(open|reviewing|recovered|closed)$")
class OwnershipEvidenceCreate(BaseModel):
    document_type: str=Field(pattern=r"^(purchase_receipt|carrier_record|gift_statement|other)$")
    statement: str=Field(min_length=20,max_length=1000)
class OwnershipEvidenceReview(BaseModel):
    decision: str=Field(pattern=r"^(reviewed|rejected)$")
    original_document_inspected: bool
    review_reference: str=Field(min_length=10,max_length=128)
    review_note: str=Field(min_length=10,max_length=240)

class TrustedContactInvite(BaseModel):
    contact_user_id: UUID
    expires_in_days: int=Field(default=30,ge=1,le=30)

class EmergencyRescueCreate(BaseModel):
    device_id: UUID
    contact_ids: list[UUID]=Field(min_length=1,max_length=10)
    include_last_location: bool=False
    create_recovery_case: bool=True
    activate_lost_mode: bool=False
    message: str=Field(default="Please contact me about device recovery.",min_length=10,max_length=280)

class ProtectionPreferenceUpdate(BaseModel):
    separation_enabled: bool=False
    travel_guard_enabled: bool=False
    battery_alert_threshold: int=Field(default=15,ge=5,le=50)
