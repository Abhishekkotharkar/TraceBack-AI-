"""Canonical installation proofs and remote-command state rules."""
import base64
import hashlib
from datetime import datetime, timezone

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec


STATUSES = {"pending", "delivered", "executed", "failed", "expired"}
TERMINAL_STATUSES = {"executed", "failed", "expired"}
ANDROID_ACTIONS = {
    "ring", "stop_ringing", "lost_mode_enable", "lost_mode_disable",
    "lost_contact_message", "request_location", "complete_recovery",
}


def canonical_installation_proof(purpose: str, installation_id, ownership_epoch: int,
                                 timestamp: int, nonce: str, *fields: str) -> bytes:
    if purpose not in {"commands-pull", "command-ack", "push-register", "push-revoke"}:
        raise ValueError("Unsupported installation proof purpose")
    parts = [f"traceback-{purpose}-v1", str(installation_id), str(ownership_epoch), str(timestamp), nonce]
    parts.extend(fields)
    return "|".join(parts).encode("utf-8")


def verify_p256_signature(public_key_b64: str, signature_b64: str, payload: bytes) -> bool:
    try:
        public_bytes = base64.b64decode(public_key_b64, validate=True)
        signature = base64.b64decode(signature_b64, validate=True)
        key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), public_bytes)
        key.verify(signature, payload, ec.ECDSA(hashes.SHA256()))
        return True
    except (ValueError, InvalidSignature):
        return False


def request_fingerprint(device_id, installation_id, ownership_epoch: int, action: str, message: str | None) -> str:
    normalized = "" if message is None else " ".join(message.split())
    raw = f"{device_id}|{installation_id}|{ownership_epoch}|{action}|{normalized}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def command_is_expired(expires_at: datetime, now: datetime | None = None) -> bool:
    current = now or datetime.now(timezone.utc)
    return expires_at <= current


def can_transition(current: str, target: str) -> bool:
    if current == target:
        return True
    return (current == "pending" and target in {"delivered", "failed", "expired"}) or (
        current == "delivered" and target in {"executed", "failed", "expired"}
    )
