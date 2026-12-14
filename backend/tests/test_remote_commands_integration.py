"""Requires the configured disposable PostgreSQL and Redis services."""
import base64
import secrets
import time
from uuid import UUID, uuid4

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi.testclient import TestClient

from app.main import app
from app.remote_command_security import canonical_installation_proof


def _new_user(client):
    phone = "+1555" + str(secrets.randbelow(10_000_000)).zfill(7)
    challenge = client.post("/api/v1/auth/otp/challenges", json={"phone": phone})
    assert challenge.status_code == 202, challenge.text
    session = client.post("/api/v1/auth/otp/verify", json={
        "challenge_id": challenge.json()["challenge_id"],
        "code": challenge.json()["development_code"],
    })
    assert session.status_code == 200, session.text
    return {"Authorization": "Bearer " + session.json()["access_token"]}


def _mfa(client, headers):
    import pyotp
    enrollment = client.post("/api/v1/auth/mfa/totp/enroll", headers=headers)
    assert enrollment.status_code == 201, enrollment.text
    response = client.post("/api/v1/auth/mfa/totp/confirm", headers=headers, json={"code": pyotp.TOTP(enrollment.json()["secret"]).now()})
    assert response.status_code == 200, response.text


def _enroll_android(client, headers, platform="android"):
    private = ec.generate_private_key(ec.SECP256R1())
    public = base64.b64encode(private.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)).decode()
    enrolled = client.post("/api/v1/devices", headers=headers, json={"label": "remote-command-test", "platform": platform, "public_key": public})
    assert enrolled.status_code == 201, enrolled.text
    body = enrolled.json()
    signature = base64.b64encode(private.sign(body["challenge"].encode(), ec.ECDSA(hashes.SHA256()))).decode()
    proved = client.post("/api/v1/installations/prove", headers=headers, json={"challenge_id": body["enrollment_challenge_id"], "signature": signature})
    assert proved.status_code == 200, proved.text
    return UUID(body["traceback_device_id"]), UUID(body["installation_id"]), private


def _installation_proof(private, purpose, installation, epoch=1, *fields):
    timestamp = int(time.time())
    nonce = secrets.token_urlsafe(24)
    canonical = canonical_installation_proof(purpose, installation, epoch, timestamp, nonce, *fields)
    signature = base64.b64encode(private.sign(canonical, ec.ECDSA(hashes.SHA256()))).decode()
    return {"ownership_epoch": epoch, "timestamp": timestamp, "nonce": nonce, "signature": signature}


def test_remote_commands_owner_epoch_signature_idempotency_replay_and_acknowledgement():
    test_ip = f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}"
    with TestClient(app, client=(test_ip, 12345)) as client:
        owner = _new_user(client)
        other = _new_user(client)
        _mfa(client, owner)
        device_id, installation_id, private = _enroll_android(client, owner)
        key = str(uuid4())
        payload = {"action": "lost_mode_enable", "expires_in_seconds": 180, "idempotency_key": key}
        created = client.post(f"/api/v1/devices/{device_id}/remote-commands", headers=owner, json=payload)
        assert created.status_code == 202, created.text
        assert created.json()["status"] == "pending"
        duplicate = client.post(f"/api/v1/devices/{device_id}/remote-commands", headers=owner, json=payload)
        assert duplicate.status_code == 202 and duplicate.json()["command_id"] == created.json()["command_id"]
        conflict = client.post(f"/api/v1/devices/{device_id}/remote-commands", headers=owner, json={**payload, "action": "lost_mode_disable"})
        assert conflict.status_code == 409
        assert client.get(f"/api/v1/devices/{device_id}/remote-commands", headers=other).status_code == 404

        proof = _installation_proof(private, "commands-pull", installation_id)
        pull = client.post(f"/api/v1/installations/{installation_id}/commands/pull", json=proof)
        assert pull.status_code == 200 and len(pull.json()["items"]) == 1
        assert pull.json()["items"][0]["command_id"] == created.json()["command_id"]
        replay = client.post(f"/api/v1/installations/{installation_id}/commands/pull", json=proof)
        assert replay.status_code == 409

        command_id = created.json()["command_id"]
        ack_proof = _installation_proof(private, "command-ack", installation_id, 1, str(command_id), "executed", "")
        ack = client.post(f"/api/v1/remote-commands/{command_id}/ack", json={**ack_proof, "installation_id": str(installation_id), "status": "executed"})
        assert ack.status_code == 200 and ack.json()["status"] == "executed"
        history = client.get(f"/api/v1/devices/{device_id}/remote-commands", headers=owner)
        assert history.status_code == 200 and history.json()["items"][0]["status"] == "executed"


def test_remote_commands_accept_recent_auth_and_reject_ios_executor():
    test_ip = f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}"
    with TestClient(app, client=(test_ip, 12345)) as client:
        owner = _new_user(client)
        device_id, _, _ = _enroll_android(client, owner)
        denied = client.post(f"/api/v1/devices/{device_id}/remote-commands", headers=owner, json={"action": "ring", "expires_in_seconds": 60})
        # OTP registration created a fresh authenticated session, which is
        # the supported step-up fallback when the account has no MFA factor.
        assert denied.status_code == 202
        _mfa(client, owner)
        ios_device_id, _, _ = _enroll_android(client, owner, platform="ios")
        unavailable = client.post(f"/api/v1/devices/{ios_device_id}/remote-commands", headers=owner, json={"action": "ring", "expires_in_seconds": 60})
        assert unavailable.status_code == 409
        assert unavailable.json()["detail"]["code"] == "platform_command_executor_unavailable"
