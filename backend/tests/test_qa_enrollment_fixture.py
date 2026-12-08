"""Disposable verified-phone fixture; never usable with shared environments."""
from datetime import datetime, timezone
from urllib.parse import urlsplit
from uuid import UUID
import secrets

import httpx
import pytest
from sqlalchemy import delete

from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import User, UserCredential


def require_isolated_qa_database(environment: str, database_url: str) -> None:
    database_name = urlsplit(database_url).path.lstrip("/").split("?", 1)[0]
    if environment != "development" or database_name != "traceback_test":
        raise RuntimeError("Verified QA fixture is restricted to development database traceback_test")


@pytest.mark.parametrize("environment,database", [
    ("staging", "postgresql+asyncpg://host/traceback_test"),
    ("production", "postgresql+asyncpg://host/traceback_test"),
    ("development", "postgresql+asyncpg://host/customer_data"),
])
def test_qa_fixture_refuses_non_isolated_targets(environment, database):
    with pytest.raises(RuntimeError):
        require_isolated_qa_database(environment, database)


@pytest.mark.asyncio
async def test_local_qa_verified_account_can_enroll_but_unverified_account_cannot():
    require_isolated_qa_database(settings.environment, settings.database_url)
    email = f"traceback-qa-owner-{secrets.token_hex(6)}@example.test"
    phone = "+1555" + str(secrets.randbelow(10_000_000)).zfill(7)
    user_id = None
    ip = f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254) + 1}"
    async with app.router.lifespan_context(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, client=(ip, 12345)),
        base_url="http://qa-test",
    ) as client:
        try:
            signup = await client.post("/api/v1/auth/register/email", json={
                "name": "Disposable TraceBack QA owner", "email": email,
                "password": secrets.token_urlsafe(24),
            })
            assert signup.status_code == 201
            user_id = UUID(signup.json()["user_id"])
            headers = {"Authorization": "Bearer " + signup.json()["access_token"]}
            async with SessionLocal() as db, db.begin():
                db.add(UserCredential(user_id=user_id, kind="phone", subject=phone,
                                     verified_at=datetime.now(timezone.utc)))
            from base64 import b64encode
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.asymmetric import ec
            from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
            private_key = ec.generate_private_key(ec.SECP256R1())
            public_key = b64encode(private_key.public_key().public_bytes(
                Encoding.X962, PublicFormat.UncompressedPoint
            )).decode()
            enrolled = await client.post("/api/v1/devices", headers=headers, json={
                "label": "Disposable QA phone", "platform": "android",
                "public_key": public_key, "hardware_info": {"model": "QA fixture"},
            })
            assert enrolled.status_code == 201, enrolled.text
            assert enrolled.json()["activation_state"] == "pending_key_proof"

            ordinary = await client.post("/api/v1/auth/register/email", json={
                "email": f"unverified-{secrets.token_hex(6)}@example.test",
                "password": secrets.token_urlsafe(24),
            })
            denied = await client.post("/api/v1/devices", headers={
                "Authorization": "Bearer " + ordinary.json()["access_token"]
            }, json={"label": "Unverified", "platform": "android",
                     "public_key": public_key, "hardware_info": {}})
            assert denied.status_code == 403
        finally:
            if user_id:
                async with SessionLocal() as db, db.begin():
                    await db.execute(delete(User).where(User.id == user_id))
