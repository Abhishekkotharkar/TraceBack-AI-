"""Authenticated SMS transports for existing server-generated OTPs.

No provider credentials are committed. Sending occurs only when a complete
provider configuration is present; provider errors are reduced to a generic result.
"""
import json
from urllib.parse import quote, urlsplit

import httpx

from .config import settings


class SmsNotConfigured(RuntimeError):
    pass


class SmsDeliveryFailed(RuntimeError):
    pass


def development_delivery_enabled() -> bool:
    # A selected real provider must never fall back to exposing OTPs.
    return settings.environment == "development" and not settings.sms_provider


def gateway_url() -> str | None:
    try:
        value = (settings.sms_gateway_url or "").rstrip("/")
        parsed = urlsplit(value)
        if (not parsed.hostname or parsed.username is not None or parsed.password is not None
                or parsed.query or parsed.fragment or parsed.path or "?" in value or "#" in value):
            return None
        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            return None
        if parsed.scheme != "https" and not (
            parsed.scheme == "http" and settings.environment == "development"
            and parsed.hostname in ("127.0.0.1", "localhost", "::1", "host.docker.internal")
        ):
            return None
        return value
    except ValueError:
        return None


def configured() -> bool:
    if settings.sms_provider == "free_otp_gateway":
        key = settings.sms_gateway_api_key or ""
        return bool(gateway_url() and 32 <= len(key) <= 256
                    and key.isascii() and not any(c.isspace() for c in key)
                    and not key.startswith(("replace-", "paste-", "change-me")))
    return bool(
        settings.sms_provider == "twilio"
        and settings.sms_twilio_account_sid
        and settings.sms_twilio_auth_token
        and settings.sms_twilio_messaging_service_sid
    )


async def send_otp(phone: str, code: str, *, transport: httpx.AsyncBaseTransport | None = None) -> None:
    if not configured():
        raise SmsNotConfigured("SMS delivery is not configured")
    message = f"Your TraceBack AI verification code is {code}. It expires in {settings.otp_ttl_seconds} seconds."
    if settings.sms_provider == "free_otp_gateway":
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(8.0, connect=3.0), transport=transport,
                follow_redirects=False, trust_env=False,
            ) as client:
                async with client.stream("POST", gateway_url() + "/api/send", headers={
                    "X-API-Key": settings.sms_gateway_api_key,
                }, json={"phone_number": phone, "message": message, "sensitive": True}) as response:
                    if not 200 <= response.status_code < 300:
                        raise ValueError("Gateway rejected request")
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > 65536:
                            raise ValueError("Oversized response")
                    result = json.loads(body)
                    if (not isinstance(result, dict) or result.get("success") is not True
                            or type(result.get("sms_id")) is not int or result["sms_id"] <= 0):
                        raise ValueError("Invalid gateway acknowledgement")
        except (httpx.HTTPError, ValueError) as exc:
            raise SmsDeliveryFailed("SMS provider did not accept the message") from exc
        return
    account_sid = settings.sms_twilio_account_sid or ""
    url = f"https://api.twilio.com/2010-04-01/Accounts/{quote(account_sid, safe='')}/Messages.json"
    try:
        async with httpx.AsyncClient(
            auth=(account_sid, settings.sms_twilio_auth_token or ""),
            timeout=httpx.Timeout(8.0, connect=3.0),
            transport=transport,
            follow_redirects=False,
        ) as client:
            response = await client.post(url, data={
                "To": phone,
                "MessagingServiceSid": settings.sms_twilio_messaging_service_sid,
                "Body": message,
            })
            response.raise_for_status()
    except (httpx.HTTPError, ValueError) as exc:
        # Provider responses may contain phone numbers and message details.
        # Do not propagate or log them from this boundary.
        raise SmsDeliveryFailed("SMS provider did not accept the message") from exc
