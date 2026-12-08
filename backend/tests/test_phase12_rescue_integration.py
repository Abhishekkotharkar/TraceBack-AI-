"""Requires the configured PostgreSQL/PostGIS and Redis services."""
import secrets
from fastapi.testclient import TestClient
from app.main import app
from test_ownership_lifecycle_integration import _enable_mfa, _enroll_device, _new_user


def test_trusted_contact_rescue_is_owner_scoped_expiring_and_revocable():
    client_ip = f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}"
    with TestClient(app, client=(client_ip, 23456)) as client:
        owner = _new_user(client, "+1555" + str(secrets.randbelow(10_000_000)).zfill(7))
        contact = _new_user(client, "+1555" + str(secrets.randbelow(10_000_000)).zfill(7))
        outsider = _new_user(client, "+1555" + str(secrets.randbelow(10_000_000)).zfill(7))
        _enable_mfa(client, owner)
        device_id, _ = _enroll_device(client, owner)

        # Resolve the opaque contact account ID from its freshly issued token claims.
        import jwt
        contact_id = jwt.decode(contact["Authorization"].removeprefix("Bearer "), options={"verify_signature": False})["sub"]
        invite = client.post("/api/v1/trusted-contacts", headers=owner, json={"contact_user_id": contact_id,"expires_in_days":14})
        assert invite.status_code == 201, invite.text
        contact_id = invite.json()["contact_id"]
        assert client.post(f"/api/v1/trusted-contacts/{contact_id}/accept", headers=owner).status_code == 404
        assert client.post(f"/api/v1/trusted-contacts/{contact_id}/accept", headers=contact).status_code == 200

        location_denied = client.post("/api/v1/emergency-rescues", headers=owner, json={"device_id":device_id,"contact_ids":[contact_id],"include_last_location":True})
        assert location_denied.status_code == 403
        rescue = client.post("/api/v1/emergency-rescues", headers=owner, json={"device_id":device_id,"contact_ids":[contact_id],"include_last_location":False,"activate_lost_mode":True})
        assert rescue.status_code == 201, rescue.text
        assert rescue.json()["dispatch_contacted"] is False
        assert rescue.json()["lost_mode"] == {"requested": True, "acknowledged": False}
        rescue_id = rescue.json()["rescue_ids"][0]
        assert client.get(f"/api/v1/emergency-rescues/{rescue_id}", headers=outsider).status_code == 404
        inbox = client.get("/api/v1/emergency-rescues/inbox", headers=contact)
        assert inbox.status_code == 200 and inbox.json()[0]["rescue_id"] == rescue_id
        detail = client.get(f"/api/v1/emergency-rescues/{rescue_id}", headers=contact)
        assert detail.status_code == 200
        assert detail.json()["owner_identity_disclosed"] is False
        assert detail.json()["snapshot"]["location"] is None

        health = client.get(f"/api/v1/devices/{device_id}/protection-health", headers=owner)
        assert health.status_code == 200
        assert health.json()["os_permission_status"] == "unknown_until_client_report"
        assert health.json()["hardware_shutdown_or_reset_prevention"] is False
        preference = client.put(f"/api/v1/devices/{device_id}/protection-preferences", headers=owner, json={"travel_guard_enabled":True,"separation_enabled":True,"battery_alert_threshold":20})
        assert preference.status_code == 200 and preference.json()["ble_runtime"].startswith("disabled")
        assert client.get(f"/api/v1/devices/{device_id}/protection-preferences", headers=outsider).status_code == 404

        revoked = client.delete(f"/api/v1/trusted-contacts/{contact_id}", headers=owner)
        assert revoked.status_code == 200
        assert client.get(f"/api/v1/emergency-rescues/{rescue_id}", headers=contact).status_code == 404
