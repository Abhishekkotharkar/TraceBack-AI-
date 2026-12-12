from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request, Response
from pydantic import ValidationError

from app import main
from app.config import Settings
from app.schemas import OtpStart, RecoveryVerify
from app.services import IdentityService


def request_for_test():
    return Request({"type": "http", "method": "POST", "path": "/test", "headers": [], "client": ("203.0.113.8", 443), "server": ("test", 443), "scheme": "https", "query_string": b""})


def test_missing_environment_setting_defaults_to_production(monkeypatch):
    monkeypatch.delenv("TRACEBACK_ENVIRONMENT", raising=False)
    settings = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://localhost/test",
        otp_pepper="test-otp-pepper-value-long-enough",
        token_signing_key="test-token-signing-value-long-enough",
        device_data_key="test-device-data-value-long-enough",
    )
    assert settings.environment == "production"


@pytest.mark.parametrize("missing_key", [True, False])
def test_configuration_validation_errors_hide_secret_inputs(monkeypatch, missing_key):
    monkeypatch.delenv("TRACEBACK_DEVICE_DATA_KEY", raising=False)
    values = {
        "database_url": "postgresql+asyncpg://fixture:private-db-password@localhost/test",
        "otp_pepper": "fixture-otp-pepper-value-long-enough",
        "token_signing_key": "fixture-token-signing-key-long-enough",
    }
    if not missing_key:
        values["device_data_key"] = "private-short-key"

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, **values)

    diagnostic = str(error.value)
    assert "device_data_key" in diagnostic
    assert "input_value=" not in diagnostic
    assert "private-db-password" not in diagnostic
    assert "private-short-key" not in diagnostic


@pytest.mark.asyncio
async def test_session_reports_phone_verification_without_exposing_phone(monkeypatch):
    class SessionDbStub:
        def __init__(self, phone_credential):
            self.phone_credential = phone_credential

        def add(self, row):
            row.id = uuid4()

        async def flush(self):
            return None

        async def scalar(self, statement):
            return self.phone_credential

    user_id = uuid4()
    pending = await IdentityService(SessionDbStub(None))._session(SimpleNamespace(id=user_id))
    verified = await IdentityService(SessionDbStub(uuid4()))._session(SimpleNamespace(id=user_id))

    assert pending["phone_verified"] is False
    assert verified["phone_verified"] is True
    assert "phone" not in pending
    assert "phone" not in verified


@pytest.mark.asyncio
async def test_account_recovery_uses_account_and_ip_rate_limit(monkeypatch):
    calls = []

    async def record_limit(request, route, **kwargs):
        calls.append((route, kwargs))

    async def recover(self, phone, code):
        return {"user_id": "test"}

    monkeypatch.setattr(main, "rate_limit", record_limit)
    monkeypatch.setattr(main.IdentityService, "recover", recover)
    body = RecoveryVerify(phone="+15551234567", recovery_code="synthetic-recovery-code")

    result = await main.recover(body, request_for_test(), object())

    assert result == {"user_id": "test"}
    assert calls == [("account_recovery", {"account": body.phone, "limit": 5, "window": 900})]


@pytest.mark.asyncio
async def test_otp_does_not_disclose_development_code_in_production(monkeypatch):
    async def allow_limit(*args, **kwargs):
        return None

    class RedisStub:
        async def incr(self, key):
            return 1

        async def expire(self, key, seconds):
            return True

    class IdentityStub:
        def __init__(self, db):
            pass

        async def start_otp(self, phone):
            return uuid4(), "123456"

    monkeypatch.setattr(main, "rate_limit", allow_limit)
    monkeypatch.setattr(main, "redis", RedisStub())
    monkeypatch.setattr(main, "IdentityService", IdentityStub)
    monkeypatch.setattr(main, "settings", SimpleNamespace(environment="production", otp_ttl_seconds=300))

    with pytest.raises(HTTPException) as error:
        await main.start_otp(OtpStart(phone="+15551234567"), request_for_test(), object())

    assert getattr(error.value, "status_code", None) == 503


@pytest.mark.asyncio
async def test_phone_link_simulation_is_unavailable_outside_development(monkeypatch):
    async def allow_step_up(*args, **kwargs):
        return None

    monkeypatch.setattr(main, "require_owner_step_up", allow_step_up)
    monkeypatch.setattr(main, "settings", SimpleNamespace(environment="staging"))
    with pytest.raises(HTTPException) as error:
        await main.start_phone_link(OtpStart(phone="+15551234567"), request_for_test(), SimpleNamespace(id=uuid4()), object())
    assert getattr(error.value, "status_code", None) == 503


@pytest.mark.asyncio
async def test_logout_clears_refresh_cookie_at_original_path_and_dev_secure_mode(monkeypatch):
    monkeypatch.setattr(main, "settings", SimpleNamespace(environment="development"))
    request = request_for_test()
    request.state.session = SimpleNamespace(revoked_at=None)
    response = Response()

    await main.logout(response, request, (None, []), object())

    cookie_headers = [value.decode() for name, value in response.raw_headers if name.lower() == b"set-cookie"]
    assert any('access_token=""' in value.lower() and "path=/;" in value.lower() and "secure" not in value.lower() for value in cookie_headers)
    assert any('refresh_token=""' in value.lower() and "path=/api/v1/auth;" in value.lower() and "secure" not in value.lower() for value in cookie_headers)
