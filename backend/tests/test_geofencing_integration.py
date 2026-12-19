"""PostGIS/authorization checks requiring the disposable backend test stack."""
from base64 import b64encode
from datetime import datetime, timedelta, timezone
import secrets
from uuid import UUID, uuid4

import httpx
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from sqlalchemy import func, select

from app.config import settings
from app.db import SessionLocal
from app.geofencing import MAX_GEOFENCE_ACCURACY_M
from app.location_security import location_signature_payload
from app.main import app
from app.models import GeofenceAlert, Notification, SafeZone, UserCredential
from app.schemas import LocationReport
from test_qa_enrollment_fixture import require_isolated_qa_database


@pytest.mark.asyncio
async def test_safe_zone_transitions_uncertainty_revocation_and_owner_isolation():
    require_isolated_qa_database(settings.environment, settings.database_url)
    client_ip = f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}"
    async with app.router.lifespan_context(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, client=(client_ip, 12345)), base_url="http://qa-test"
    ) as client:
        email = f"geofence-owner-{secrets.token_hex(8)}@example.test"
        signup = await client.post("/api/v1/auth/register/email", json={"email": email, "password": secrets.token_urlsafe(24)})
        assert signup.status_code == 201
        owner_id = UUID(signup.json()["user_id"])
        owner = {"Authorization": "Bearer " + signup.json()["access_token"]}
        other_signup = await client.post("/api/v1/auth/register/email", json={"email": f"geofence-other-{secrets.token_hex(8)}@example.test", "password": secrets.token_urlsafe(24)})
        assert other_signup.status_code == 201
        other = {"Authorization": "Bearer " + other_signup.json()["access_token"]}
        async with SessionLocal() as db, db.begin():
            db.add(UserCredential(user_id=owner_id, kind="phone", subject="+1555"+str(secrets.randbelow(10_000_000)).zfill(7), verified_at=datetime.now(timezone.utc)))

        private = ec.generate_private_key(ec.SECP256R1())
        public = b64encode(private.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)).decode()
        enrolled = await client.post("/api/v1/devices", headers=owner, json={"label": "Safe-zone QA", "platform": "android", "public_key": public, "hardware_info": {}})
        assert enrolled.status_code == 201, enrolled.text
        device_id = enrolled.json()["traceback_device_id"]
        installation_id = enrolled.json()["installation_id"]
        proof = b64encode(private.sign(enrolled.json()["challenge"].encode(), ec.ECDSA(hashes.SHA256()))).decode()
        activated = await client.post("/api/v1/installations/prove", headers=owner, json={"challenge_id": enrolled.json()["enrollment_challenge_id"], "signature": proof})
        assert activated.status_code == 200
        zone_path = f"/api/v1/devices/{device_id}/safe-zones"
        alerts_path = f"/api/v1/devices/{device_id}/geofence-alerts"
        assert (await client.get(zone_path, headers=other)).status_code == 404
        no_consent = await client.post(zone_path, headers=owner, json={"name":"Home","latitude":0,"longitude":12.5,"radius_m":500})
        assert no_consent.status_code == 403 and no_consent.json()["detail"]["code"] == "location_consent_required"
        consent_path = f"/api/v1/installations/{installation_id}/consents"
        permission_path = f"/api/v1/installations/{installation_id}/permissions"
        assert (await client.post(consent_path, headers=owner, json={"purpose":"location","granted":True})).status_code == 200
        assert (await client.post(permission_path, headers=owner, json={"purpose":"location","granted":True})).status_code == 200
        created = await client.post(zone_path, headers=owner, json={"name":"  Home  ","latitude":0,"longitude":12.5,"radius_m":500,"notify_entry":True,"notify_exit":False})
        assert created.status_code == 201, created.text
        zone_id = created.json()["id"]
        assert created.json()["name"] == "Home" and created.json()["monitoring_state"] == "armed_waiting_for_consented_report"
        assert (await client.put(zone_path + f"/{zone_id}", headers=other, json={"name":"Home","latitude":0,"longitude":12.5,"radius_m":500,"enabled":True,"notify_entry":True,"notify_exit":True})).status_code == 404

        devices = await client.get("/api/v1/devices", headers=owner)
        epoch = next(row["ownership_epoch"] for row in devices.json() if row["id"] == device_id)

        def signed(at, longitude, accuracy=20):
            body = LocationReport(
                event_id=uuid4(), installation_id=installation_id, ownership_epoch=epoch,
                latitude=0, longitude=longitude, accuracy_m=accuracy, observed_at=at,
                signature="x"*88,
            )
            body.signature = b64encode(private.sign(location_signature_payload(body), ec.ECDSA(hashes.SHA256()))).decode()
            return body.model_dump(mode="json")

        now = datetime.now(timezone.utc)
        # First clear fix establishes the state without a synthetic alert.
        inside = await client.post(f"/api/v1/devices/{device_id}/locations", headers=owner, json=signed(now, 12.5))
        assert inside.status_code == 201
        # Uncertainty overlaps the boundary, so the prior inside state remains.
        uncertain = await client.post(f"/api/v1/devices/{device_id}/locations", headers=owner, json=signed(now+timedelta(seconds=1), 12.5045, 100))
        assert uncertain.status_code == 201
        # Definite exit records history but is excluded by the user's exit preference.
        outside = await client.post(f"/api/v1/devices/{device_id}/locations", headers=owner, json=signed(now+timedelta(seconds=2), 12.51))
        assert outside.status_code == 201
        # Re-entry is enabled and creates one durable in-app notification.
        entry_report = signed(now+timedelta(seconds=3), 12.5)
        entry = await client.post(f"/api/v1/devices/{device_id}/locations", headers=owner, json=entry_report)
        assert entry.status_code == 201
        duplicate_entry = await client.post(f"/api/v1/devices/{device_id}/locations", headers=owner, json=entry_report)
        assert duplicate_entry.status_code == 201 and duplicate_entry.json()["duplicate"] is True

        alerts = await client.get(alerts_path, headers=owner)
        assert alerts.status_code == 200 and alerts.headers["cache-control"] == "no-store"
        items = alerts.json()["items"]
        assert [item["transition"] for item in items] == ["entry", "exit"]
        assert items[0]["notification_queued"] is True and items[1]["notification_queued"] is False
        assert "latitude" not in str(items) and "longitude" not in str(items)
        denied = await client.get(alerts_path, headers=other)
        assert denied.status_code == 404 and "distance_m" not in denied.text
        async with SessionLocal() as db:
            assert await db.scalar(select(func.count()).select_from(GeofenceAlert).where(GeofenceAlert.device_id==UUID(device_id))) == 2
            assert await db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id==owner_id,Notification.kind=="geofence_entry")) == 1

        # Poor accuracy and stale observations cannot move state or alert.
        poor = await client.post(f"/api/v1/devices/{device_id}/locations", headers=owner, json=signed(now+timedelta(seconds=4), 12.51, MAX_GEOFENCE_ACCURACY_M+1))
        assert poor.status_code == 201
        stale = await client.post(f"/api/v1/devices/{device_id}/locations", headers=owner, json=signed(now-timedelta(hours=1), 12.51))
        assert stale.status_code == 201
        async with SessionLocal() as db:
            assert await db.scalar(select(func.count()).select_from(GeofenceAlert).where(GeofenceAlert.device_id==UUID(device_id))) == 2

        # Consent withdrawal disables zones immediately and prevents alert reads.
        assert (await client.post(consent_path, headers=owner, json={"purpose":"location","granted":False})).status_code == 200
        async with SessionLocal() as db:
            zone = await db.scalar(select(SafeZone).where(SafeZone.id==UUID(zone_id)))
            assert zone is not None and zone.enabled is False and zone.last_state == "unknown"
        assert (await client.get(alerts_path, headers=owner)).status_code == 403
        assert (await client.post(f"/api/v1/devices/{device_id}/locations", headers=owner, json=signed(now+timedelta(seconds=5), 12.51))).status_code == 403
        # Owner history deletion remains available after consent withdrawal;
        # location cascades remove linked alert and in-app notification rows.
        assert (await client.delete(f"/api/v1/devices/{device_id}/locations", headers=owner)).status_code == 200
        async with SessionLocal() as db:
            assert await db.scalar(select(func.count()).select_from(GeofenceAlert).where(GeofenceAlert.device_id==UUID(device_id))) == 0
            assert await db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id==owner_id,Notification.kind=="geofence_entry")) == 0
        deleted = await client.delete(zone_path + f"/{zone_id}", headers=owner)
        assert deleted.status_code == 200
        assert (await client.get(zone_path, headers=owner)).json()["items"] == []
