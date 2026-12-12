"""Optional FCM/APNs wake-up delivery; payloads contain no command content."""
import json
import time
from dataclasses import dataclass

import httpx
import jwt

from .config import settings


@dataclass(frozen=True)
class PushResult:
    state: str
    revoke_token: bool = False


def configured(provider: str) -> bool:
    if provider == "fcm":
        return bool(settings.fcm_project_id and settings.fcm_service_account_json)
    # APNs transport is not implemented; report it unavailable until a reviewed sender exists.
    if provider == "apns":
        return False
    return False


async def _fcm_access_token(account: dict) -> str:
    now = int(time.time())
    token_uri = account.get("token_uri")
    if not isinstance(token_uri, str) or not token_uri.startswith("https://"):
        raise ValueError("FCM service account token endpoint must use HTTPS")
    assertion = jwt.encode({
        "iss": account["client_email"],
        "scope": "https://www.googleapis.com/auth/firebase.messaging",
        "aud": token_uri,
        "iat": now,
        "exp": now + 300,
    }, account["private_key"], algorithm="RS256")
    async with httpx.AsyncClient(timeout=8) as client:
        response = await client.post(token_uri, data={
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": assertion,
        })
        response.raise_for_status()
        token = response.json().get("access_token")
        if not isinstance(token, str) or not token:
            raise ValueError("FCM OAuth response did not include an access token")
        return token


async def send_wake(provider: str, token: str, command_id, installation_id, ttl_seconds: int) -> PushResult:
    """Send only a wake hint. App pull and signed acknowledgement own command state."""
    if not configured(provider):
        return PushResult("not_configured")
    expires = int(time.time()) + max(1, min(ttl_seconds, 900))
    # The provider already addresses a single app installation by its opaque
    # token. Keep command, device, owner and location identifiers off vendor
    # payloads; the authenticated app pulls its own command queue.
    data = {"type": "sync"}
    try:
        if provider == "fcm":
            account = json.loads(settings.fcm_service_account_json or "{}")
            access = await _fcm_access_token(account)
            async with httpx.AsyncClient(timeout=8) as client:
                response = await client.post(
                    f"https://fcm.googleapis.com/v1/projects/{settings.fcm_project_id}/messages:send",
                    headers={"Authorization": f"Bearer {access}"},
                    json={"message": {
                        "token": token,
                        "data": data,
                        "android": {"priority": "HIGH", "ttl": f"{max(1, expires-int(time.time()))}s"},
                    }},
                )
            if response.status_code in (404, 410) or "UNREGISTERED" in response.text:
                return PushResult("disabled", revoke_token=True)
            if response.is_success:
                return PushResult("accepted")
            return PushResult("retry")

    except Exception:
        return PushResult("retry")
    return PushResult("not_configured")
