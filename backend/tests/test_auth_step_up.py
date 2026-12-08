import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.main import require_owner_step_up
from app import main
from app.schemas import OtpStart, OtpVerify


class FakeDatabase:
    def __init__(self, factor_exists=False):
        self.factor_exists = factor_exists

    async def scalar(self, _query):
        return "factor" if self.factor_exists else None


def request_with_session(*, age_seconds=0, mfa_verified_at=None):
    now = datetime.now(timezone.utc)
    return SimpleNamespace(state=SimpleNamespace(session=SimpleNamespace(
        created_at=now - timedelta(seconds=age_seconds),
        mfa_verified_at=mfa_verified_at,
    )))


def test_recent_account_auth_satisfies_step_up_without_mfa():
    asyncio.run(require_owner_step_up(request_with_session(age_seconds=60), SimpleNamespace(id=uuid4()), FakeDatabase()))


def test_stale_or_missing_account_auth_is_rejected_without_mfa():
    with pytest.raises(HTTPException) as stale:
        asyncio.run(require_owner_step_up(request_with_session(age_seconds=301), SimpleNamespace(id=uuid4()), FakeDatabase()))
    assert stale.value.status_code == 403

    request = SimpleNamespace(state=SimpleNamespace(session=SimpleNamespace(created_at=None, mfa_verified_at=None)))
    with pytest.raises(HTTPException) as missing:
        asyncio.run(require_owner_step_up(request, SimpleNamespace(id=uuid4()), FakeDatabase()))
    assert missing.value.status_code == 403


def test_mfa_accounts_require_a_fresh_step_up_code():
    user = SimpleNamespace(id=uuid4())
    db = FakeDatabase(factor_exists=True)
    fresh = request_with_session(age_seconds=600, mfa_verified_at=datetime.now(timezone.utc))
    asyncio.run(require_owner_step_up(fresh, user, db))

    stale = request_with_session(age_seconds=0, mfa_verified_at=datetime.now(timezone.utc) - timedelta(minutes=6))
    with pytest.raises(HTTPException) as failure:
        asyncio.run(require_owner_step_up(stale, user, db))
    assert failure.value.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize("route", ["challenge", "verify"])
@pytest.mark.parametrize("missing_mfa", [True, False])
async def test_phone_link_routes_require_fresh_mfa_before_side_effects(monkeypatch, route, missing_mfa):
    monkeypatch.setattr(main, "settings", SimpleNamespace(environment="development"))

    async def unexpected_limit(*args, **kwargs):
        pytest.fail("Phone-link processing must stop before rate limiting or challenge access when MFA is stale")

    monkeypatch.setattr(main, "rate_limit", unexpected_limit)
    request = request_with_session(
        age_seconds=0,
        mfa_verified_at=None if missing_mfa else datetime.now(timezone.utc) - timedelta(minutes=6),
    )
    user = SimpleNamespace(id=uuid4())
    db = FakeDatabase(factor_exists=True)
    with pytest.raises(HTTPException) as failure:
        if route == "challenge":
            await main.start_phone_link(OtpStart(phone="+15551234567"), request, user, db)
        else:
            await main.verify_phone_link(OtpVerify(challenge_id=uuid4(), code="123456"), request, user, db)
    assert failure.value.status_code == 403
    assert failure.value.detail == "Fresh MFA verification required"
