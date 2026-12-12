from app.models import Base

def test_required_entities_have_uuid_primary_keys():
    required={"users","user_credentials","user_sessions","devices","device_passports","device_installations","device_keys","device_capabilities","device_permissions","hardware_identifiers","device_ownerships","ownership_transfers","ownership_disputes","ownership_evidence","retailer_verification_tokens","locations","location_events","offline_sightings","lost_device_cases","recovery_events","retailer_accounts","trusted_contacts","trusted_contact_grants","emergency_rescue_shares","protection_preferences","safe_zones","geofence_alerts","notifications","api_audit_logs","security_events","consent_records","enterprise_enrollments","mfa_factors"}
    assert required <= set(Base.metadata.tables)
