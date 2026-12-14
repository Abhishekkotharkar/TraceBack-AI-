import asyncio
from types import SimpleNamespace
from uuid import uuid4

from app.main import account_security_snapshot
from app import main
from fastapi.testclient import TestClient


class FakeDatabase:
    def __init__(self, scalar_values):
        self.scalar_values = iter(scalar_values)

    async def scalar(self, _query):
        return next(self.scalar_values)


def test_account_security_status_reports_mfa_and_available_recovery_codes():
    snapshot = asyncio.run(account_security_snapshot(uuid4(), FakeDatabase(["factor-id", 2])))

    assert snapshot == {
        "mfa_enabled": True,
        "unused_recovery_codes": 2,
        "backup_recovery_ready": True,
    }


def test_account_security_status_reports_unconfigured_account_without_a_device():
    snapshot = asyncio.run(account_security_snapshot(uuid4(), FakeDatabase([None, 0])))

    assert snapshot == {
        "mfa_enabled": False,
        "unused_recovery_codes": 0,
        "backup_recovery_ready": False,
    }


def test_security_status_route_is_authenticated_rate_limited_and_audited(monkeypatch):
    user = SimpleNamespace(id=uuid4())
    db = FakeDatabase(["factor-id", 1, "admin-role-id"])
    db.audit_rows = []
    db.add = db.audit_rows.append
    rate_calls = []

    async def allow_rate_limit(*args, **kwargs):
        rate_calls.append((args, kwargs))

    async def current_user_override():
        return user

    async def database_override():
        yield db

    monkeypatch.setattr(main, "rate_limit", allow_rate_limit)
    main.app.dependency_overrides[main.current_user] = current_user_override
    main.app.dependency_overrides[main.db_session] = database_override
    try:
        response = TestClient(main.app).get("/api/v1/auth/security-status")
    finally:
        main.app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["mfa_enabled"] is True
    assert response.json()["unused_recovery_codes"] == 1
    assert response.json()["is_admin"] is True
    assert "user_id" not in response.json()
    assert rate_calls[0][0][1] == "account_security_status"
    assert rate_calls[0][1]["account"] == str(user.id)
    assert db.audit_rows[0].action == "auth.security_status_read"


def test_security_status_route_rejects_missing_authentication():
    response = TestClient(main.app).get("/api/v1/auth/security-status")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"
