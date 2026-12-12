from datetime import datetime, timezone, timedelta
import pytest
from pydantic import ValidationError
from app.schemas import LocationReport

def report(**updates):
    data={"installation_id":"00000000-0000-0000-0000-000000000001","ownership_epoch":2,"latitude":18.5,"longitude":73.8,"accuracy_m":35.2,"observed_at":datetime.now(timezone.utc).isoformat(),"battery_percent":19,"charging":False,"network_type":"cellular","signature":"x"*80}
    data.update(updates)
    return LocationReport(**data)

def test_location_report_bounds_accuracy_and_telemetry():
    value=report()
    assert value.latitude==18.5 and value.accuracy_m==35.2 and value.battery_percent==19
    with pytest.raises(ValidationError): report(latitude=91)
    with pytest.raises(ValidationError): report(longitude=181)
    with pytest.raises(ValidationError): report(accuracy_m=-1)
    with pytest.raises(ValidationError): report(battery_percent=101)
    with pytest.raises(ValidationError): report(network_type="carrier-id")

def test_location_time_accepts_timezone_aware_values():
    now=datetime.now(timezone.utc)
    assert report(observed_at=now.isoformat()).observed_at.tzinfo is not None
    with pytest.raises(ValidationError): report(observed_at="not-a-time")

def test_signature_canonicalization_is_stable_and_binds_identity_epoch_and_payload():
    from app.location_security import location_signature_payload
    a=report()
    assert location_signature_payload(a)==location_signature_payload(a)
    assert location_signature_payload(a)!=location_signature_payload(report(ownership_epoch=3))
    assert location_signature_payload(a)!=location_signature_payload(report(latitude=18.6))
    assert location_signature_payload(a)!=location_signature_payload(report(battery_percent=18))

def test_location_event_id_is_bound_to_signed_payload():
    from app.location_security import location_signature_payload
    first=report(event_id="a0000000-0000-4000-8000-000000000001")
    second=report(event_id="a0000000-0000-4000-8000-000000000002")
    assert location_signature_payload(first)!=location_signature_payload(second)
