"""Realtime authorization integration tests; requires the disposable PostGIS/Redis test stack."""
from base64 import b64encode
from datetime import datetime, timezone
import secrets
import time
import asyncio
from uuid import UUID,uuid4

from fastapi.testclient import TestClient
from fastapi import WebSocketDisconnect
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from sqlalchemy.ext.asyncio import async_sessionmaker,create_async_engine
from sqlalchemy import update

from app import main
from app.config import settings
from app.location_security import location_signature_payload
from app.models import DeviceOwnership,UserCredential
from app.schemas import LocationReport
from test_qa_enrollment_fixture import require_isolated_qa_database


def test_realtime_ticket_owner_scope_event_and_consent_revocation(monkeypatch):
    require_isolated_qa_database(settings.environment, settings.database_url)
    monkeypatch.setattr(settings, "websocket_allowed_origins", "http://qa.test")
    with TestClient(main.app, base_url="http://qa.test") as client:
        email=f"rie-ws-owner-{secrets.token_hex(8)}@example.test"
        password=secrets.token_urlsafe(24)
        registered=client.post("/api/v1/auth/register/email",json={"email":email,"password":password})
        assert registered.status_code==201
        owner_id=UUID(registered.json()["user_id"])
        owner={"Authorization":"Bearer "+registered.json()["access_token"]}
        nonowner_result=client.post("/api/v1/auth/register/email",json={"email":f"rie-ws-other-{secrets.token_hex(8)}@example.test","password":secrets.token_urlsafe(24)})
        assert nonowner_result.status_code==201
        nonowner={"Authorization":"Bearer "+nonowner_result.json()["access_token"]}
        async def seed_verified_owner():
            engine=create_async_engine(settings.database_url)
            sessions=async_sessionmaker(engine,expire_on_commit=False)
            async with sessions() as db,db.begin():
                db.add(UserCredential(user_id=owner_id,kind="phone",subject="+1555"+str(secrets.randbelow(10_000_000)).zfill(7),verified_at=datetime.now(timezone.utc)))
            await engine.dispose()
        asyncio.run(seed_verified_owner())
        private=ec.generate_private_key(ec.SECP256R1())
        public=b64encode(private.public_key().public_bytes(Encoding.X962,PublicFormat.UncompressedPoint)).decode()
        enrolled=client.post("/api/v1/devices",headers=owner,json={"label":"Realtime QA phone","platform":"android","public_key":public,"hardware_info":{}})
        assert enrolled.status_code==201,enrolled.text
        proof=b64encode(private.sign(enrolled.json()["challenge"].encode(),ec.ECDSA(hashes.SHA256()))).decode()
        activated=client.post("/api/v1/installations/prove",headers=owner,json={"challenge_id":enrolled.json()["enrollment_challenge_id"],"signature":proof})
        assert activated.status_code==200
        device_id=enrolled.json()["traceback_device_id"]
        installation_id=enrolled.json()["installation_id"]
        epoch=next(row["ownership_epoch"] for row in client.get("/api/v1/devices",headers=owner).json() if row["id"]==device_id)
        consent_path=f"/api/v1/installations/{installation_id}/consents"
        permission_path=f"/api/v1/installations/{installation_id}/permissions"
        assert client.post(consent_path,headers=owner,json={"purpose":"location","granted":True}).status_code==200
        assert client.post(permission_path,headers=owner,json={"purpose":"location","granted":True}).status_code==200
        ticket_path="/api/v1/realtime/location-ticket"
        assert client.post(ticket_path,headers=nonowner,json={"device_id":device_id}).status_code==404
        minted=client.post(ticket_path,headers=owner,json={"device_id":device_id})
        assert minted.status_code==201,minted.text

        with client.websocket_connect("/api/v1/realtime/locations",headers={"Origin":"http://qa.test"}) as socket:
            socket.send_json({"type":"authenticate","ticket":minted.json()["ticket"]})
            ready=socket.receive_json()
            assert ready["type"]=="ready" and ready["device_id"]==device_id
            now=datetime.now(timezone.utc)
            report=LocationReport(event_id=uuid4(),installation_id=installation_id,ownership_epoch=epoch,latitude=18.5,longitude=73.8,accuracy_m=25,observed_at=now,battery_percent=None,charging=None,network_type="wifi",signature="x"*88)
            report.signature=b64encode(private.sign(location_signature_payload(report),ec.ECDSA(hashes.SHA256()))).decode()
            posted=client.post(f"/api/v1/devices/{device_id}/locations",headers=owner,json=report.model_dump(mode="json"))
            assert posted.status_code==201,posted.text
            event=socket.receive_json()
            assert event["type"]=="location.available" and event["device_id"]==device_id
            assert "latitude" not in event and "longitude" not in event
            assert client.post(consent_path,headers=owner,json={"purpose":"location","granted":False}).status_code==200
            # The active subscription must revalidate consent even if the phone
            # has no further reports to publish.
            deadline=time.monotonic()+15
            closed=False
            while time.monotonic()<deadline:
                try:
                    if socket.receive_json().get("type")=="heartbeat": continue
                except WebSocketDisconnect as exc:
                    closed=exc.code==4403
                    break
            assert closed, "socket stayed open after consent withdrawal"

        assert client.post(consent_path,headers=owner,json={"purpose":"location","granted":True}).status_code==200
        assert client.post(permission_path,headers=owner,json={"purpose":"location","granted":True}).status_code==200
        owner_ticket=client.post(ticket_path,headers=owner,json={"device_id":device_id})
        assert owner_ticket.status_code==201
        with client.websocket_connect("/api/v1/realtime/locations",headers={"Origin":"http://qa.test"}) as socket:
            socket.send_json({"type":"authenticate","ticket":owner_ticket.json()["ticket"]})
            assert socket.receive_json()["type"]=="ready"
            async def advance_epoch():
                engine=create_async_engine(settings.database_url)
                sessions=async_sessionmaker(engine,expire_on_commit=False)
                async with sessions() as db,db.begin():
                    await db.execute(update(DeviceOwnership).where(DeviceOwnership.device_id==UUID(device_id),DeviceOwnership.ended_at.is_(None)).values(epoch=epoch+1))
                await engine.dispose()
            asyncio.run(advance_epoch())
            deadline=time.monotonic()+15
            closed=False
            while time.monotonic()<deadline:
                try: socket.receive_json()
                except WebSocketDisconnect as exc:
                    closed=exc.code==4403
                    break
            assert closed, "socket stayed open after the ownership epoch changed"

        current_epoch_ticket=client.post(ticket_path,headers=owner,json={"device_id":device_id})
        assert current_epoch_ticket.status_code==201
        with client.websocket_connect("/api/v1/realtime/locations",headers={"Origin":"http://qa.test"}) as socket:
            socket.send_json({"type":"authenticate","ticket":current_epoch_ticket.json()["ticket"]})
            assert socket.receive_json()["type"]=="ready"
            assert client.post("/api/v1/auth/logout",headers=owner).status_code==200
            deadline=time.monotonic()+15
            closed=False
            while time.monotonic()<deadline:
                try: socket.receive_json()
                except WebSocketDisconnect as exc:
                    closed=exc.code==4403
                    break
            assert closed, "socket stayed open after the account session was revoked"

        reused=client.websocket_connect("/api/v1/realtime/locations",headers={"Origin":"http://qa.test"})
        with reused as socket:
            socket.send_json({"type":"authenticate","ticket":minted.json()["ticket"]})
            with pytest.raises(WebSocketDisconnect) as closed:
                socket.receive_json()
            assert closed.value.code==4401


@pytest.mark.asyncio
async def test_realtime_authorization_rejects_expired_access_ticket_before_database(monkeypatch):
    assert await main.realtime_authorized({"access_expires_at":0}) is False
