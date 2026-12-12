"""Exercise account registration through the in-process API and test database."""
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID
import httpx
import jwt
import pytest
from app.main import app
from sqlalchemy import select, delete
from app.db import SessionLocal, engine
from app.models import User, UserCredential, UserSession


@pytest.mark.asyncio
async def test_real_password_signup_login_and_unverified_phone():
    email = f"registration-check-{secrets.token_hex(8)}@example.invalid"
    password = secrets.token_urlsafe(24)
    phone = "+1555" + str(secrets.randbelow(10_000_000)).zfill(7)
    payload = {"name": "Synthetic registration test", "phone": phone, "email": email, "password": password}
    uid = None
    other_uid = None
    try:
        test_ip = f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254) + 1}"
        transport = httpx.ASGITransport(app=app, client=(test_ip, 12345))
        async with app.router.lifespan_context(app), httpx.AsyncClient(transport=transport, base_url="http://test", timeout=20) as client:
            response = await client.post("/api/v1/auth/register/email", json=payload)
            assert response.status_code == 201, response.status_code
            uid = UUID(response.json()["user_id"])
            assert (await client.post("/api/v1/auth/register/email", json=payload)).status_code == 409
            assert (await client.post("/api/v1/auth/login", json={"email": email, "password": "wrong"})).status_code == 401
            login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
            assert login.status_code == 200
            assert UUID(login.json()["user_id"]) == uid
            headers = {"Authorization": "Bearer " + login.json()["access_token"]}
            session_id = UUID(jwt.decode(login.json()["access_token"], options={"verify_signature": False})["sid"])
            assert (await client.get("/api/v1/devices", headers=headers)).status_code == 200
            assert (await client.put("/api/v1/auth/profile", headers=headers, json={"name": payload["name"], "email": email, "password": password})).status_code == 403
            async with SessionLocal() as db:
                session = await db.get(UserSession, session_id)
                session.created_at = datetime.now(timezone.utc) - timedelta(minutes=6)
                await db.commit()
            stale_challenge = await client.post("/api/v1/auth/phone-link/challenges", headers=headers, json={"phone": phone})
            assert stale_challenge.status_code == 403
            async with SessionLocal() as db:
                session = await db.get(UserSession, session_id)
                session.created_at = datetime.now(timezone.utc)
                await db.commit()
            challenge = await client.post("/api/v1/auth/phone-link/challenges", headers=headers, json={"phone": phone})
            assert challenge.status_code == 202, challenge.text
            challenge_data = challenge.json()
            assert challenge_data.get("development_code"), "Development provider must return its test code"
            other_email = f"phone-link-other-{secrets.token_hex(8)}@example.invalid"
            other_signup = await client.post("/api/v1/auth/register/email", json={"email": other_email, "password": secrets.token_urlsafe(24)})
            other_uid = UUID(other_signup.json()["user_id"])
            other_headers = {"Authorization": "Bearer " + other_signup.json()["access_token"]}
            wrong_owner = await client.post("/api/v1/auth/phone-link/verify", headers=other_headers, json={"challenge_id": challenge_data["challenge_id"], "code": challenge_data["development_code"]})
            assert wrong_owner.status_code == 400
            async with SessionLocal() as db:
                session = await db.get(UserSession, session_id)
                session.created_at = datetime.now(timezone.utc) - timedelta(minutes=6)
                await db.commit()
            stale_verify = await client.post("/api/v1/auth/phone-link/verify", headers=headers, json={"challenge_id": challenge_data["challenge_id"], "code": challenge_data["development_code"]})
            assert stale_verify.status_code == 403
            async with SessionLocal() as db:
                session = await db.get(UserSession, session_id)
                session.created_at = datetime.now(timezone.utc)
                await db.commit()
            verified = await client.post("/api/v1/auth/phone-link/verify", headers=headers, json={"challenge_id": challenge_data["challenge_id"], "code": challenge_data["development_code"]})
            assert verified.status_code == 200, verified.text
            assert verified.json() == {"phone_verified": True}
            replay = await client.post("/api/v1/auth/phone-link/verify", headers=headers, json={"challenge_id": challenge_data["challenge_id"], "code": challenge_data["development_code"]})
            assert replay.status_code == 400
            duplicate_challenge = await client.post("/api/v1/auth/phone-link/challenges", headers=other_headers, json={"phone": phone})
            assert duplicate_challenge.status_code == 202
            duplicate = await client.post("/api/v1/auth/phone-link/verify", headers=other_headers, json={"challenge_id": duplicate_challenge.json()["challenge_id"], "code": duplicate_challenge.json()["development_code"]})
            assert duplicate.status_code == 409
        async with SessionLocal() as db:
            user = await db.get(User, uid)
            assert user.display_name == payload["name"]
            assert user.unverified_phone is None
            credentials = list((await db.scalars(select(UserCredential).where(UserCredential.user_id == uid))).all())
            phone_credentials = [c for c in credentials if c.kind == "phone"]
            assert len(phone_credentials) == 1 and phone_credentials[0].subject == phone and phone_credentials[0].verified_at is not None
            assert any(c.kind == "password" and c.subject.startswith("$argon2id$") for c in credentials)
    finally:
        if uid or other_uid:
            async with SessionLocal() as db:
                async with db.begin():
                    await db.execute(delete(User).where(User.id.in_([value for value in (uid, other_uid) if value])))
        # Cleanup below the ASGI lifespan opens a new pool connection. Close it
        # on this test's loop before the next async integration test starts.
        await engine.dispose()
