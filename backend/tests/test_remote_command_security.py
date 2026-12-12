import base64
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from pydantic import ValidationError
import pytest

from app.remote_command_security import (
    can_transition,
    canonical_installation_proof,
    command_is_expired,
    request_fingerprint,
    verify_p256_signature,
)
from app.schemas import RemoteCommandInput


def test_installation_signature_binds_installation_epoch_nonce_and_action():
    private = ec.generate_private_key(ec.SECP256R1())
    public = base64.b64encode(private.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)).decode()
    installation = uuid4()
    nonce = "Q" * 32
    canonical = canonical_installation_proof("command-ack", installation, 3, 1_800_000_000, nonce, "command-1", "executed", "")
    signature = base64.b64encode(private.sign(canonical, ec.ECDSA(hashes.SHA256()))).decode()
    assert verify_p256_signature(public, signature, canonical)
    assert not verify_p256_signature(public, signature, canonical + b"changed")
    assert not verify_p256_signature(public, signature, canonical_installation_proof("command-ack", installation, 4, 1_800_000_000, nonce, "command-1", "executed", ""))


def test_command_transition_rules_prevent_delivery_after_terminal_state():
    assert can_transition("pending", "delivered")
    assert can_transition("pending", "expired")
    assert can_transition("delivered", "executed")
    assert can_transition("delivered", "failed")
    assert not can_transition("executed", "delivered")
    assert not can_transition("failed", "executed")


def test_command_expiry_and_idempotency_fingerprint_are_stable():
    now = datetime.now(timezone.utc)
    assert command_is_expired(now - timedelta(seconds=1), now)
    assert not command_is_expired(now + timedelta(seconds=1), now)
    device, installation = uuid4(), uuid4()
    first = request_fingerprint(device, installation, 2, "lost_contact_message", "  Please   call me ")
    assert first == request_fingerprint(device, installation, 2, "lost_contact_message", "Please call me")
    assert first != request_fingerprint(device, installation, 3, "lost_contact_message", "Please call me")


def test_remote_command_input_restricts_message_and_bounds_ttl():
    body = RemoteCommandInput(action="lost_contact_message", message="Call my trusted contact", expires_in_seconds=120)
    assert body.message == "Call my trusted contact"
    with pytest.raises(ValidationError):
        RemoteCommandInput(action="lost_contact_message", expires_in_seconds=120)
    with pytest.raises(ValidationError):
        RemoteCommandInput(action="ring", message="Do not attach a message to ring")
    with pytest.raises(ValidationError):
        RemoteCommandInput(action="ring", expires_in_seconds=901)
