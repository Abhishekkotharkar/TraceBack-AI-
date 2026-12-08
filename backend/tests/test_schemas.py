import base64
import pytest
from pydantic import ValidationError
from app.schemas import OtpStart,DeviceCreate

def test_e164_phone_validation():
    assert OtpStart(phone="+14155552671").phone=="+14155552671"
    with pytest.raises(ValidationError):
        OtpStart(phone="555-123")
def test_platform_allowlist():
    with pytest.raises(ValidationError):
        DeviceCreate(label="test",platform="linux",public_key="A"*50)

def test_hardware_registration_accepts_optional_battery_and_charging_fields():
    device=DeviceCreate(
        label="test",
        platform="android",
        public_key=base64.b64encode(b"\x04"+bytes(64)).decode(),
        hardware_info={"manufacturer":"Example","model":"Device","battery_percent":None,"charging":True},
    )
    assert device.hardware_info["battery_percent"] is None
    assert device.hardware_info["charging"] is True

def test_hardware_registration_rejects_invalid_charging_type():
    with pytest.raises(ValidationError):
        DeviceCreate(
            label="test",
            platform="android",
            public_key=base64.b64encode(b"\x04"+bytes(64)).decode(),
            hardware_info={"charging":"yes"},
        )
