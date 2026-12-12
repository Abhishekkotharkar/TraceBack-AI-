"""Requires the configured PostgreSQL/PostGIS and Redis services."""
import base64
import secrets
from uuid import UUID, uuid4
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi.testclient import TestClient
import pyotp
import jwt
from app.config import settings

from app.config import settings
from app.main import app
from app.models import UserRole
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool


def _use_test_ip(client: TestClient, ip: str) -> None:
    # Starlette's TestClient exposes its peer tuple on the ASGI transport.
    client._transport.client = (ip, 12345)


def _new_user(client: TestClient, phone: str):
    challenge = client.post("/api/v1/auth/otp/challenges", json={"phone": phone})
    assert challenge.status_code == 202, challenge.text
    verified = client.post("/api/v1/auth/otp/verify", json={"challenge_id": challenge.json()["challenge_id"], "code": challenge.json()["development_code"]})
    assert verified.status_code == 200, verified.text
    return {"Authorization": "Bearer " + verified.json()["access_token"]}


def _enable_mfa(client: TestClient, headers):
    enrollment = client.post("/api/v1/auth/mfa/totp/enroll", headers=headers)
    assert enrollment.status_code == 201, enrollment.text
    code = pyotp.TOTP(enrollment.json()["secret"]).now()
    verified = client.post("/api/v1/auth/mfa/totp/confirm", headers=headers, json={"code": code})
    assert verified.status_code == 200, verified.text


def _enroll_device(client: TestClient, headers):
    private = ec.generate_private_key(ec.SECP256R1())
    public = base64.b64encode(private.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)).decode()
    enrollment = client.post("/api/v1/devices", headers=headers, json={"label": "transfer-test", "platform": "android", "public_key": public})
    assert enrollment.status_code == 201, enrollment.text
    body = enrollment.json()
    signature = base64.b64encode(private.sign(body["challenge"].encode(), ec.ECDSA(hashes.SHA256()))).decode()
    proved = client.post("/api/v1/installations/prove", headers=headers, json={"challenge_id": body["enrollment_challenge_id"], "signature": signature})
    assert proved.status_code == 200, proved.text
    return body["traceback_device_id"], private


def _restore_device(client: TestClient, headers, device_id):
    private = ec.generate_private_key(ec.SECP256R1())
    public = base64.b64encode(private.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)).decode()
    enrollment = client.post(f"/api/v1/devices/{device_id}/installations", headers=headers, json={"label": "buyer-installation", "platform": "android", "public_key": public})
    assert enrollment.status_code == 201, enrollment.text
    data = enrollment.json()
    signature = base64.b64encode(private.sign(data["challenge"].encode(), ec.ECDSA(hashes.SHA256()))).decode()
    proof = client.post("/api/v1/installations/prove", headers=headers, json={"challenge_id": data["enrollment_challenge_id"], "signature": signature})
    assert proof.status_code == 200, proof.text
    return data["installation_id"]


def test_transfer_imeis_and_retailer_check_are_owner_authorized():
    test_ip = f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}"
    with TestClient(app, client=(test_ip, 12345)) as client:
        seller_phone = "+1555" + str(secrets.randbelow(10_000_000)).zfill(7)
        buyer_phone = "+1555" + str(secrets.randbelow(10_000_000)).zfill(7)
        retailer_phone = "+1555" + str(secrets.randbelow(10_000_000)).zfill(7)
        admin_phone = "+1555" + str(secrets.randbelow(10_000_000)).zfill(7)
        seller = _new_user(client, seller_phone)
        buyer = _new_user(client, buyer_phone)
        retailer = _new_user(client, retailer_phone)
        admin = _new_user(client, admin_phone)
        no_mfa = client.post(f"/api/v1/devices/{uuid4()}/transfers", headers=seller, json={"buyer_phone": buyer_phone, "method": "sale"})
        assert no_mfa.status_code == 403
        _enable_mfa(client, seller)
        _enable_mfa(client, admin)

        # A real deployment bootstraps administrative roles outside the public API.
        admin_id = jwt.decode(admin["Authorization"].removeprefix("Bearer "), options={"verify_signature": False})["sub"]
        async def grant_admin_role():
            engine = create_async_engine(settings.database_url, poolclass=NullPool)
            try:
                async with engine.begin() as connection:
                    await connection.execute(UserRole.__table__.insert().values(user_id=UUID(admin_id), role="admin"))
            finally:
                await engine.dispose()
        import asyncio
        asyncio.run(grant_admin_role())

        device_id, device_key = _enroll_device(client, seller)
        for imei in ("490154203237518", "352099001761481"):
            response = client.post(f"/api/v1/devices/{device_id}/identifiers/imei", headers=seller, json={"imei": imei})
            assert response.status_code == 201, response.text
        duplicate = client.post(f"/api/v1/devices/{device_id}/identifiers/imei", headers=seller, json={"imei": "490154203237518"})
        assert duplicate.status_code == 409
        assert client.get(f"/api/v1/devices/{device_id}/identifiers/imei", headers=seller).status_code == 200
        evidence = client.post(f"/api/v1/devices/{device_id}/ownership-evidence", headers=seller, json={"document_type": "purchase_receipt", "statement": "Original purchase receipt presented to the authorized reviewer."})
        assert evidence.status_code == 201 and evidence.json()["legal_title_verified"] is False
        evidence_detail = client.get(f"/api/v1/admin/ownership-evidence/{evidence.json()['evidence_id']}", headers=admin)
        assert evidence_detail.status_code == 200 and "receipt" in evidence_detail.json()["owner_statement"]
        evidence_review = client.post(f"/api/v1/admin/ownership-evidence/{evidence.json()['evidence_id']}/review", headers=admin, json={"decision": "reviewed", "original_document_inspected": True, "review_reference": "CASE-2026-AB12345", "review_note": "Original receipt checked against presented purchase details."})
        assert evidence_review.status_code == 200 and evidence_review.json()["evidence_level"] == "document_reviewed"

        # A remote Lost Mode request is only queued. It must not mark the
        # passport lost until the enrolled installation acknowledges it.
        lost_request = client.put(f"/api/v1/devices/{device_id}/lost-mode", headers=seller, json={"enabled": True})
        assert lost_request.status_code == 202, lost_request.text
        assert lost_request.json()["status"] == "pending"
        assert client.get(f"/api/v1/devices/{device_id}/passport", headers=seller).json()["status"] == "registered"
        # An owner-reported lost-device case is independently authoritative
        # and must still block a transfer immediately.
        lost_case = client.post(f"/api/v1/devices/{device_id}/recovery-cases", headers=seller, json={"report_type": "lost", "summary": "Owner reports this handset missing for lifecycle test."})
        assert lost_case.status_code == 201, lost_case.text
        assert client.get(f"/api/v1/devices/{device_id}/passport", headers=seller).json()["status"] == "lost"
        _use_test_ip(client, f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}")
        blocked = client.post(f"/api/v1/devices/{device_id}/transfers", headers=seller, json={"buyer_phone": buyer_phone, "method": "sale"})
        assert blocked.status_code == 409
        _use_test_ip(client, test_ip)
        recovered = client.patch(f"/api/v1/recovery-cases/{lost_case.json()['case_id']}", headers=seller, json={"state": "recovered"})
        assert recovered.status_code == 200, recovered.text
        assert client.get(f"/api/v1/devices/{device_id}/passport", headers=seller).json()["status"] == "registered"
        disable_request = client.put(f"/api/v1/devices/{device_id}/lost-mode", headers=seller, json={"enabled": False})
        assert disable_request.status_code == 202 and disable_request.json()["status"] == "pending"

        invitation = client.post(f"/api/v1/devices/{device_id}/transfers", headers=seller, json={"buyer_phone": buyer_phone, "method": "sale"})
        assert invitation.status_code == 201, invitation.text
        transfer_id = invitation.json()["transfer_id"]
        _use_test_ip(client, f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}")
        wrong_buyer = client.post("/api/v1/ownership-transfers/accept", headers=admin, json={"invitation_token": invitation.json()["invitation_token"]})
        assert wrong_buyer.status_code == 404
        _use_test_ip(client, test_ip)
        accepted = client.post("/api/v1/ownership-transfers/accept", headers=buyer, json={"invitation_token": invitation.json()["invitation_token"]})
        assert accepted.status_code == 200, accepted.text
        buyer_id = jwt.decode(buyer["Authorization"].removeprefix("Bearer "), options={"verify_signature": False})["sub"]
        proof = f"traceback-transfer-v1:{transfer_id}:{accepted.json()['device_possession_challenge']}:{buyer_id}:1".encode()
        bad_signature = base64.b64encode(b"\x00"*64).decode()
        rejected = client.post("/api/v1/ownership-transfers/complete", headers=seller, json={"transfer_id": transfer_id, "signature": bad_signature})
        assert rejected.status_code == 401
        signature = base64.b64encode(device_key.sign(proof, ec.ECDSA(hashes.SHA256()))).decode()
        completed = client.post("/api/v1/ownership-transfers/complete", headers=seller, json={"transfer_id": transfer_id, "signature": signature})
        assert completed.status_code == 200, completed.text
        assert completed.json()["new_ownership_epoch"] == 2
        assert client.get(f"/api/v1/devices/{device_id}/passport", headers=seller).status_code == 404
        new_passport = client.get(f"/api/v1/devices/{device_id}/passport", headers=buyer).json()
        assert new_passport["ownership_epoch"] == 2 and new_passport["evidence_level"] == "self_declared"
        assert client.get(f"/api/v1/devices/{device_id}/identifiers/imei", headers=seller).status_code == 404
        assert client.get(f"/api/v1/devices/{device_id}/locations", headers=seller).status_code == 404
        assert len(client.get("/api/v1/devices", headers=seller).json()) == 0
        assert client.get(f"/api/v1/ownership-transfers/{transfer_id}/receipt", headers=seller).status_code == 200
        receipt = client.get(f"/api/v1/ownership-transfers/{transfer_id}/receipt", headers=seller).json()
        assert receipt["counterparty"] == "redacted" and receipt["legal_title_verified"] is False
        assert client.post("/api/v1/ownership-transfers/accept", headers=buyer, json={"invitation_token": invitation.json()["invitation_token"]}).status_code == 404
        new_installation = _restore_device(client, buyer, device_id)
        assert new_installation

        assert client.post("/api/v1/retailer/accounts", headers=retailer, json={"business_name": "Lifecycle Test Shop"}).status_code == 201
        retailer_check = client.post("/api/v1/retailer/device-checks", headers=retailer, json={"token": "x" * 40, "imei": "490154203237518"})
        assert retailer_check.status_code == 403
        _enable_mfa(client, buyer)
        retailer_id = jwt.decode(retailer["Authorization"].removeprefix("Bearer "), options={"verify_signature": False})["sub"]
        approval = client.put(f"/api/v1/admin/retailers/{retailer_id}/verification", headers=admin, json={"approved": True, "reason": "Business registration checked by reviewer."})
        assert approval.status_code == 200, approval.text
        opened = client.post(f"/api/v1/devices/{device_id}/disputes", headers=buyer, json={"reason": "Please review a potential second-hand purchase dispute."})
        assert opened.status_code == 201
        _use_test_ip(client, f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}")
        blocked_by_dispute = client.post(f"/api/v1/devices/{device_id}/transfers", headers=buyer, json={"buyer_phone": seller_phone, "method": "gift"})
        assert blocked_by_dispute.status_code == 409
        assert client.get("/api/v1/admin/ownership-disputes", headers=admin).status_code == 200
        assert client.post(f"/api/v1/admin/ownership-disputes/{opened.json()['dispute_id']}/resolve", headers=admin, json={"resolution": "Reviewed the submitted dispute and closed this review."}).status_code == 200
        token = client.post(f"/api/v1/devices/{device_id}/retailer-verification-tokens", headers=buyer)
        assert token.status_code == 201, token.text
        clear = client.post("/api/v1/retailer/device-checks", headers=retailer, json={"token": token.json()["token"], "imei": "490154203237518"})
        assert clear.status_code == 200 and clear.json()["match"] and clear.json()["status"] == "no_report_recorded"
        assert clear.json()["owner_identity_disclosed"] is False and clear.json()["clean_title_claimed"] is False
        assert client.post("/api/v1/retailer/device-checks", headers=retailer, json={"token": token.json()["token"], "imei": "490154203237518"}).status_code == 404
        buyer_lost_request = client.put(f"/api/v1/devices/{device_id}/lost-mode", headers=buyer, json={"enabled": True})
        assert buyer_lost_request.status_code == 202 and buyer_lost_request.json()["status"] == "pending"
        buyer_lost_case = client.post(f"/api/v1/devices/{device_id}/recovery-cases", headers=buyer, json={"report_type": "stolen", "summary": "Owner reports a theft concern for lifecycle test."})
        assert buyer_lost_case.status_code == 201, buyer_lost_case.text
        assert client.get(f"/api/v1/devices/{device_id}/passport", headers=buyer).json()["status"] == "lost"
        flagged_token = client.post(f"/api/v1/devices/{device_id}/retailer-verification-tokens", headers=buyer).json()["token"]
        flagged = client.post("/api/v1/retailer/device-checks", headers=retailer, json={"token": flagged_token, "imei": "490154203237518", "escalate": True})
        assert flagged.status_code == 200 and flagged.json()["status"] == "review_required" and flagged.json()["referral_id"]
        admin_list = client.get("/api/v1/admin/ownership-disputes", headers=admin)
        assert admin_list.status_code == 200
        assert any(row["dispute_id"] == flagged.json()["referral_id"] for row in admin_list.json())
        resolved = client.post(f"/api/v1/admin/ownership-disputes/{flagged.json()['referral_id']}/resolve", headers=admin, json={"resolution": "Reviewed evidence; escalate through the official owner process."})
        assert resolved.status_code == 200 and resolved.json()["state"] == "resolved"
