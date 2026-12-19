"""RIE Phase 2: real ASGI/auth/PostGIS checks in the disposable test harness."""
from base64 import b64encode
from datetime import datetime, timedelta, timezone
import secrets
from uuid import UUID, uuid4

import httpx
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from sqlalchemy import func, select, update
from geoalchemy2 import WKTElement

from app.config import settings
from app.db import SessionLocal
from app.main import app, redis
from app.models import UserCredential, DevicePermission, DeviceTelemetry, Location
from app.schemas import LocationReport
from app.location_security import location_signature_payload
from test_qa_enrollment_fixture import require_isolated_qa_database


@pytest.mark.asyncio
async def test_rie_owner_location_consent_and_isolation(monkeypatch):
    require_isolated_qa_database(settings.environment, settings.database_url)
    ip = f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}"
    async with app.router.lifespan_context(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, client=(ip, 12345)), base_url="http://qa-test"
    ) as client:
        email = f"rie-owner-{secrets.token_hex(8)}@example.test"
        password = secrets.token_urlsafe(24)
        signup = await client.post("/api/v1/auth/register/email", json={"email": email, "password": password})
        assert signup.status_code == 201
        owner_id = UUID(signup.json()["user_id"])
        owner = {"Authorization": "Bearer " + signup.json()["access_token"]}
        other = await client.post("/api/v1/auth/register/email", json={"email": f"rie-other-{secrets.token_hex(8)}@example.test", "password": secrets.token_urlsafe(24)})
        assert other.status_code == 201
        nonowner = {"Authorization": "Bearer " + other.json()["access_token"]}
        # Existing local-only verified fixture policy; no runtime bypass.
        async with SessionLocal() as db, db.begin():
            db.add(UserCredential(user_id=owner_id, kind="phone", subject="+1555"+str(secrets.randbelow(10_000_000)).zfill(7), verified_at=datetime.now(timezone.utc)))
        private = ec.generate_private_key(ec.SECP256R1())
        public = b64encode(private.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)).decode()
        enroll = await client.post("/api/v1/devices", headers=owner, json={"label": "RIE fixture phone", "platform": "android", "public_key": public, "hardware_info": {}})
        assert enroll.status_code == 201, enroll.text
        device = enroll.json()
        proof = b64encode(private.sign(device["challenge"].encode(), ec.ECDSA(hashes.SHA256()))).decode()
        activation = await client.post("/api/v1/installations/prove", headers=owner, json={"challenge_id": device["enrollment_challenge_id"], "signature": proof})
        assert activation.status_code == 200
        device_id = device["traceback_device_id"]
        installation_id = device["installation_id"]
        path = f"/api/v1/devices/{device_id}/locations"
        consent_path = f"/api/v1/installations/{installation_id}/consents"
        permission_path = f"/api/v1/installations/{installation_id}/permissions"
        client.cookies.clear()  # Anonymous assertion must not reuse signup cookies.
        assert (await client.get(path)).status_code == 401
        assert (await client.get(path, headers=nonowner)).status_code == 404
        assert (await client.get(path, headers=owner)).status_code == 403
        assert (await client.get("/api/v1/devices/not-a-uuid/locations", headers=owner)).status_code == 422
        assert (await client.get(f"/api/v1/devices/{uuid4()}/locations", headers=owner)).status_code == 404
        assert (await client.post(consent_path, headers=owner, json={"purpose": "location", "granted": True})).status_code == 200
        # Product consent never manufactures an Android OS permission grant.
        permission_blocked = await client.get(path, headers=owner)
        assert permission_blocked.status_code == 403
        assert permission_blocked.json()["detail"]["code"] == "location_permission_required"
        assert (await client.post(permission_path, headers=nonowner, json={"purpose": "location", "granted": True})).status_code == 404
        assert (await client.post(permission_path, headers=owner, json={"purpose": "location", "granted": True})).status_code == 200
        empty = await client.get(path, headers=owner)
        assert empty.status_code == 200 and empty.json()["items"] == []
        assert empty.json()["latest_telemetry"] is None
        assert empty.json()["connection_status"] == "unknown"
        listed = await client.get("/api/v1/devices", headers=owner)
        epoch = next(row["ownership_epoch"] for row in listed.json() if row["id"] == device_id)
        now = datetime.now(timezone.utc)

        def signed(observed, latitude, battery=None, event_id=None):
            body = LocationReport(event_id=event_id or uuid4(), installation_id=installation_id, ownership_epoch=epoch, latitude=latitude, longitude=12.5, accuracy_m=32.5, observed_at=observed, battery_percent=battery, charging=False if battery is not None else None, network_type="wifi", signature="x"*88)
            body.signature = b64encode(private.sign(location_signature_payload(body), ec.ECDSA(hashes.SHA256()))).decode()
            return body.model_dump(mode="json")

        old = signed(now-timedelta(hours=1), 1.25)
        assert (await client.post(path, headers=owner, json=old)).status_code == 201
        stale = await client.get(path, headers=owner)
        assert stale.json()["items"][0]["fresh"] is False
        current = signed(now, 1.5, 42)
        assert (await client.post(path, headers=owner, json=current)).status_code == 201
        duplicate = await client.post(path, headers=owner, json=current)
        assert duplicate.status_code == 201 and duplicate.json()["duplicate"] is True
        async with SessionLocal() as db:
            assert await db.scalar(select(func.count()).select_from(Location).where(Location.device_id==UUID(device_id),Location.client_event_id==UUID(current["event_id"]))) == 1
            assert await db.scalar(select(func.count()).select_from(DeviceTelemetry).where(DeviceTelemetry.device_id==UUID(device_id),DeviceTelemetry.ownership_epoch==epoch,DeviceTelemetry.observed_at==now)) == 1
        conflict = dict(current)
        conflict["latitude"] = 1.6
        conflict["signature"] = b64encode(private.sign(location_signature_payload(LocationReport(**conflict)), ec.ECDSA(hashes.SHA256()))).decode()
        conflict_response = await client.post(path, headers=owner, json=conflict)
        assert conflict_response.status_code == 409 and conflict_response.json()["detail"]["code"] == "location_event_id_conflict"
        # An older offline report arriving later must not replace the latest fix.
        assert (await client.post(path, headers=owner, json=signed(now-timedelta(minutes=45), 1.35))).status_code == 201
        login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200
        second = {"Authorization": "Bearer " + login.json()["access_token"]}
        saved = await client.get(path, headers=second)
        assert saved.status_code == 200
        assert saved.headers["cache-control"] == "no-store"
        result = saved.json()
        point = result["items"][0]
        assert point["latitude"] == 1.5 and point["accuracy_m"] == 32.5
        assert point["observed_at"] and point["received_at"] and point["source"] == "fused" and point["fresh"] is True
        assert result["latest_telemetry"]["battery_percent"] == 42
        assert result["connection_status"] == "online"
        assert result["last_contact_at"]
        # Address resolution accepts only a retained owner report ID and calls
        # the configured provider after an explicit authenticated request.
        provider_calls = []
        class FakeGeocoderClient:
            def __init__(self, *args, **kwargs): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return None
            async def get(self, url, params):
                provider_calls.append((url, params))
                return type("ProviderResponse", (), {"status_code": 200, "content": b'{"display_name":"Synthetic nearby place"}', "json": lambda self: {"display_name": "Synthetic nearby place"}})()
        monkeypatch.setattr(httpx, "AsyncClient", FakeGeocoderClient)
        await redis.delete("location-address:provider-throttle")
        address_path = f"/api/v1/devices/{device_id}/locations/{point['id']}/address"
        address = await client.get(address_path, headers=second)
        assert address.status_code == 200 and address.json()["address"] == "Synthetic nearby place"
        assert address.json()["approximate"] is True and address.json()["attribution"]
        assert len(provider_calls) == 1 and "lat" in provider_calls[0][1] and "lon" in provider_calls[0][1]
        client.cookies.clear()
        assert (await client.get(address_path)).status_code == 401
        assert (await client.get(address_path, headers=nonowner)).status_code == 404
        first_page = await client.get(path + "?limit=2", headers=second)
        assert first_page.status_code == 200 and len(first_page.json()["items"]) == 2
        cursor = first_page.json()["next_cursor"]
        assert cursor
        second_page = await client.get(path + "?limit=2&cursor=" + cursor, headers=second)
        assert second_page.status_code == 200 and len(second_page.json()["items"]) == 1
        assert not ({item["id"] for item in first_page.json()["items"]} & {item["id"] for item in second_page.json()["items"]})
        assert second_page.json()["next_cursor"] is None
        assert (await client.get(path + "?cursor=invalid", headers=second)).status_code == 422
        assert (await client.get(path, params={"start_at": (now+timedelta(hours=1)).isoformat()}, headers=second)).status_code == 422
        assert (await client.get(path, params={"start_at": now.isoformat(), "end_at": (now-timedelta(seconds=1)).isoformat()}, headers=second)).status_code == 422
        bounded = await client.get(path, params={"start_at": (now-timedelta(hours=2)).isoformat(), "end_at": (now-timedelta(minutes=30)).isoformat()}, headers=second)
        assert bounded.status_code == 200 and len(bounded.json()["items"]) == 2
        assert all(datetime.fromisoformat(item["observed_at"].replace("Z", "+00:00")) <= now-timedelta(minutes=30) for item in bounded.json()["items"])
        async with SessionLocal() as db, db.begin():
            db.add(Location(device_id=UUID(device_id), installation_id=UUID(installation_id), ownership_epoch=epoch, point=WKTElement("POINT(12.5 1.75)", srid=4326), observed_at=now-timedelta(days=4), accuracy_m=50, source="fused"))
            db.add(DeviceTelemetry(device_id=UUID(device_id), installation_id=UUID(installation_id), ownership_epoch=epoch, battery_percent=20, charging=False, network_type="wifi", observed_at=now-timedelta(days=4)))
        assert (await client.put(path + "/retention", headers=owner, json={"retention_days": 3})).json()["retention_days"] == 3
        retained = await client.get(path, headers=second)
        assert retained.json()["retention_days"] == 3 and len(retained.json()["items"]) == 3
        async with SessionLocal() as db:
            assert await db.scalar(select(func.count()).select_from(Location).where(Location.device_id==UUID(device_id), Location.observed_at<now-timedelta(days=3))) == 0
            assert await db.scalar(select(func.count()).select_from(DeviceTelemetry).where(DeviceTelemetry.device_id==UUID(device_id), DeviceTelemetry.observed_at<now-timedelta(days=3))) == 0
        assert (await client.put(path + "/retention", headers=owner, json={"retention_days": 8})).status_code == 422
        assert (await client.put(path + "/retention", headers=nonowner, json={"retention_days": 3})).status_code == 404
        assert (await client.delete(path, headers=nonowner)).status_code == 404
        denied = await client.get(path, headers=nonowner)
        assert denied.status_code == 404 and "latitude" not in denied.text
        # A reported permission revocation hides the saved point even while
        # account consent still exists. No Android OS permission is inferred.
        async with SessionLocal() as db, db.begin():
            await db.execute(update(DevicePermission).where(DevicePermission.installation_id==UUID(installation_id), DevicePermission.purpose=="location").values(revoked_at=now))
        permission_denied = await client.get(path, headers=owner)
        assert permission_denied.status_code == 403
        assert permission_denied.json()["detail"]["code"] == "location_permission_required"
        permission_report_denied = await client.post(path, headers=owner, json=signed(now + timedelta(seconds=1), 2.25))
        assert permission_report_denied.status_code == 403
        assert permission_report_denied.json()["detail"]["code"] == "location_permission_required"
        assert (await client.post(consent_path, headers=owner, json={"purpose": "location", "granted": True})).status_code == 200
        # Re-granting product consent still cannot restore a denied platform permission.
        still_permission_denied = await client.get(path, headers=owner)
        assert still_permission_denied.status_code == 403
        assert still_permission_denied.json()["detail"]["code"] == "location_permission_required"
        assert (await client.post(permission_path, headers=owner, json={"purpose": "location", "granted": True})).status_code == 200
        # Retention and ownership epochs apply even to authorized owner reads.
        async with SessionLocal() as db, db.begin():
            await db.execute(update(Location).where(Location.device_id==UUID(device_id)).values(ownership_epoch=epoch+1))
        assert (await client.get(path, headers=owner)).json()["items"] == []
        # The earlier event ID is already present on a deliberately stale
        # ownership-epoch row. Use a fresh report to verify deletion of a
        # current-epoch point after consent is withdrawn.
        current_after_epoch_change = signed(now + timedelta(seconds=1), 1.55)
        assert (await client.post(path, headers=owner, json=current_after_epoch_change)).status_code == 201
        assert (await client.post(consent_path, headers=owner, json={"purpose": "location", "granted": False})).status_code == 200
        revoked = await client.get(path, headers=second)
        assert revoked.status_code == 403 and "latitude" not in revoked.text
        assert revoked.json()["detail"]["code"] == "location_consent_required"
        deleted = await client.delete(path, headers=owner)
        assert deleted.status_code == 200 and deleted.json()["deleted_locations"] == 1
        async with SessionLocal() as db:
            assert await db.scalar(select(func.count()).select_from(Location).where(Location.device_id==UUID(device_id), Location.ownership_epoch==epoch)) == 0
        consent_report_denied = await client.post(path, headers=owner, json=current)
        assert consent_report_denied.status_code == 403
        assert consent_report_denied.json()["detail"]["code"] == "location_consent_required"
