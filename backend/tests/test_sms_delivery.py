import httpx
import pytest

from app import sms_delivery
from app.config import settings


@pytest.mark.asyncio
async def test_twilio_sms_delivery_sends_only_to_configured_endpoint(monkeypatch):
    monkeypatch.setattr(settings, "sms_provider", "twilio")
    monkeypatch.setattr(settings, "sms_twilio_account_sid", "AC" + "a" * 32)
    monkeypatch.setattr(settings, "sms_twilio_auth_token", "unit-test-secret")
    monkeypatch.setattr(settings, "sms_twilio_messaging_service_sid", "MG" + "b" * 32)
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = request.read().decode()
        return httpx.Response(201, json={"sid": "SMtest"})

    await sms_delivery.send_otp(
        "+15555550123", "123456", transport=httpx.MockTransport(handler)
    )
    assert seen["url"].startswith("https://api.twilio.com/2010-04-01/Accounts/")
    assert seen["auth"].startswith("Basic ")
    assert "To=%2B15555550123" in seen["body"]
    assert "123456" in seen["body"]


@pytest.mark.asyncio
async def test_twilio_sms_delivery_fails_closed_without_complete_configuration(monkeypatch):
    monkeypatch.setattr(settings, "sms_provider", "twilio")
    monkeypatch.setattr(settings, "sms_twilio_account_sid", None)
    monkeypatch.setattr(settings, "sms_twilio_auth_token", None)
    monkeypatch.setattr(settings, "sms_twilio_messaging_service_sid", None)
    with pytest.raises(sms_delivery.SmsNotConfigured):
        await sms_delivery.send_otp("+15555550123", "123456")


@pytest.mark.asyncio
async def test_twilio_provider_errors_are_sanitized(monkeypatch):
    monkeypatch.setattr(settings, "sms_provider", "twilio")
    monkeypatch.setattr(settings, "sms_twilio_account_sid", "AC" + "a" * 32)
    monkeypatch.setattr(settings, "sms_twilio_auth_token", "unit-test-secret")
    monkeypatch.setattr(settings, "sms_twilio_messaging_service_sid", "MG" + "b" * 32)

    def handler(_request):
        return httpx.Response(401, text="provider detail with private phone data")

    with pytest.raises(sms_delivery.SmsDeliveryFailed) as error:
        await sms_delivery.send_otp(
            "+15555550123", "123456", transport=httpx.MockTransport(handler)
        )
    assert "+15555550123" not in str(error.value)
    assert "private phone" not in str(error.value)


@pytest.mark.asyncio
async def test_free_otp_gateway_sends_server_generated_code_with_auth_and_sensitive_flag(monkeypatch):
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "sms_provider", "free_otp_gateway")
    monkeypatch.setattr(settings, "sms_gateway_url", "https://sms.example.test")
    monkeypatch.setattr(settings, "sms_gateway_api_key", "gateway-test-key-" + "x" * 32)
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("x-api-key")
        seen["body"] = request.read()
        return httpx.Response(200, json={"success": True, "sms_id": 12})

    await sms_delivery.send_otp("+918104337160", "123456", transport=httpx.MockTransport(handler))
    import json
    assert seen["url"] == "https://sms.example.test/api/send"
    assert seen["auth"] == settings.sms_gateway_api_key
    assert json.loads(seen["body"]) == {
        "phone_number": "+918104337160",
        "message": "Your TraceBack AI verification code is 123456. It expires in 300 seconds.",
        "sensitive": True,
    }


@pytest.mark.asyncio
async def test_gateway_requires_https_in_production_and_never_discloses_dev_code(monkeypatch):
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "sms_provider", "free_otp_gateway")
    monkeypatch.setattr(settings, "sms_gateway_url", "http://192.168.1.50:8080")
    monkeypatch.setattr(settings, "sms_gateway_api_key", "gateway-test-key-" + "x" * 32)
    assert not sms_delivery.configured()
    assert not sms_delivery.development_delivery_enabled()
    with pytest.raises(sms_delivery.SmsNotConfigured):
        await sms_delivery.send_otp("+918104337160", "123456")


def test_loopback_http_gateway_is_allowed_only_for_explicit_development(monkeypatch):
    monkeypatch.setattr(settings, "sms_gateway_url", "http://127.0.0.1:8080")
    monkeypatch.setattr(settings, "environment", "development")
    assert sms_delivery.gateway_url() == "http://127.0.0.1:8080"
    monkeypatch.setattr(settings, "environment", "production")
    assert sms_delivery.gateway_url() is None


def test_docker_host_gateway_alias_is_development_only(monkeypatch):
    monkeypatch.setattr(settings, "sms_gateway_url", "http://host.docker.internal:18080")
    monkeypatch.setattr(settings, "environment", "development")
    assert sms_delivery.gateway_url() == "http://host.docker.internal:18080"
    monkeypatch.setattr(settings, "environment", "production")
    assert sms_delivery.gateway_url() is None
