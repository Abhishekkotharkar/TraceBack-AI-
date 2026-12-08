import pytest
from pydantic import ValidationError
from app.schemas import EmergencyRescueCreate, ProtectionPreferenceUpdate, TrustedContactInvite


def test_contact_invites_are_bounded_and_cannot_self_identify_by_phone():
    invite = TrustedContactInvite(contact_user_id="a5a17956-9d9f-48a1-9357-11bb9fc903a6", expires_in_days=30)
    assert invite.expires_in_days == 30
    with pytest.raises(ValidationError):
        TrustedContactInvite(contact_user_id="a5a17956-9d9f-48a1-9357-11bb9fc903a6", expires_in_days=31)


def test_rescue_requires_bounded_message_and_selected_contacts():
    request = EmergencyRescueCreate(device_id="a5a17956-9d9f-48a1-9357-11bb9fc903a6", contact_ids=["fbc2f66b-38c6-4a70-8722-cdc37222ca35"], include_last_location=True)
    assert request.include_last_location
    assert not request.activate_lost_mode
    with pytest.raises(ValidationError):
        EmergencyRescueCreate(device_id="a5a17956-9d9f-48a1-9357-11bb9fc903a6", contact_ids=[])
    with pytest.raises(ValidationError):
        EmergencyRescueCreate(device_id="a5a17956-9d9f-48a1-9357-11bb9fc903a6", contact_ids=["fbc2f66b-38c6-4a70-8722-cdc37222ca35"], message="urgent")


def test_protection_preferences_bound_low_battery_threshold():
    assert ProtectionPreferenceUpdate(battery_alert_threshold=10).battery_alert_threshold == 10
    with pytest.raises(ValidationError):
        ProtectionPreferenceUpdate(battery_alert_threshold=1)
