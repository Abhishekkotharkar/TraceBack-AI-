from base64 import b64encode
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from fastapi.testclient import TestClient
import pyotp
from app.main import app
from app.db import SessionLocal
from app.models import Device,DeviceInstallation,DeviceKey,DeviceOwnership,EnrollmentChallenge,User,OwnershipDispute
from sqlalchemy import delete,select
import asyncio, secrets

def test_hardware_metadata_is_authenticated_ciphertext():
    from app.services import encrypt_device_metadata
    from app.config import settings
    from cryptography.fernet import Fernet
    from hashlib import sha256
    from base64 import urlsafe_b64encode
    value='{"manufacturer":"sample","model":"fixture"}'
    ciphertext=encrypt_device_metadata(value)
    key=urlsafe_b64encode(sha256(settings.device_data_key.encode()).digest())
    assert ciphertext != value
    assert Fernet(key).decrypt(ciphertext.encode()).decode()==value

def test_device_enrollment_requires_verified_mobile_number():
    test_ip=f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}"
    with TestClient(app,client=(test_ip,12345)) as client:
        account=client.post("/api/v1/auth/register/email",json={"email":f"test-{secrets.token_hex(5)}@example.test","password":"test-password-long-enough"})
        assert account.status_code==201
        private=ec.generate_private_key(ec.SECP256R1())
        public=b64encode(private.public_key().public_bytes(Encoding.X962,PublicFormat.UncompressedPoint)).decode()
        result=client.post("/api/v1/devices",json={"label":"email-only","platform":"android","public_key":public},headers={"Authorization":"Bearer "+account.json()["access_token"]})
        assert result.status_code==403

def test_identity_registration_and_verified_restore():
    test_ip=f"10.{secrets.randbelow(256)}.{secrets.randbelow(256)}.{secrets.randbelow(254)+1}"
    with TestClient(app,client=(test_ip,12345)) as client:
        phone="+1555"+str(secrets.randbelow(10000000)).zfill(7)
        start=client.post("/api/v1/auth/otp/challenges",json={"phone":phone})
        assert start.status_code==202
        code=start.json()["development_code"]
        verified=client.post("/api/v1/auth/otp/verify",json={"challenge_id":start.json()["challenge_id"],"code":code})
        assert verified.status_code==200
        headers={"Authorization":"Bearer "+verified.json()["access_token"]}
        mfa=client.post("/api/v1/auth/mfa/totp/enroll",headers=headers)
        assert mfa.status_code==201
        mfa_confirmed=client.post("/api/v1/auth/mfa/totp/confirm",headers=headers,json={"code":pyotp.TOTP(mfa.json()["secret"]).now()})
        assert mfa_confirmed.status_code==200
        key=ec.generate_private_key(ec.SECP256R1())
        pub=b64encode(key.public_key().public_bytes(Encoding.X962,PublicFormat.UncompressedPoint)).decode()
        body={"label":"test","platform":"android","public_key":pub,"hardware_info":{"manufacturer":"sample","model":"fixture"}}
        created=client.post("/api/v1/devices",json=body,headers=headers)
        assert created.status_code==201,created.text
        data=created.json()
        assert data["traceback_device_id"] and data["installation_id"] and data["device_ownership_id"]
        assert data["activation_state"]=="pending_key_proof"
        signature=b64encode(key.sign(data["challenge"].encode(),ec.ECDSA(hashes.SHA256()))).decode()
        proof={"challenge_id":data["enrollment_challenge_id"],"signature":signature}
        assert client.post("/api/v1/installations/prove",json=proof,headers=headers).status_code==200
        assert client.post("/api/v1/installations/prove",json=proof,headers=headers).status_code==400
        assert client.get(f'/api/v1/devices/{data["traceback_device_id"]}/passport',headers=headers).json()["evidence_level"]=="self_declared"
        imei=client.post(f'/api/v1/devices/{data["traceback_device_id"]}/identifiers/imei',json={"imei":"490154203237518"},headers=headers)
        assert imei.status_code==201 and imei.json()["masked_value"]=="***********7518"
        assert imei.json()["verification"]=="checksum_only"
        assert client.post(f'/api/v1/devices/{data["traceback_device_id"]}/identifiers/imei',json={"imei":"490154203237519"},headers=headers).status_code==422
        # Duplicate active installation keys conflict rather than identifying a device.
        duplicate=client.post("/api/v1/devices",json=body,headers=headers)
        assert duplicate.status_code==409
        # Identical model declarations never cause two distinct keys to match one cloud record.
        distinct_key=ec.generate_private_key(ec.SECP256R1())
        distinct_body={**body,"public_key":b64encode(distinct_key.public_key().public_bytes(Encoding.X962,PublicFormat.UncompressedPoint)).decode()}
        distinct=client.post("/api/v1/devices",json=distinct_body,headers=headers)
        assert distinct.status_code==201
        assert distinct.json()["traceback_device_id"]!=data["traceback_device_id"]
        rotated_key=ec.generate_private_key(ec.SECP256R1())
        rotated_public=b64encode(rotated_key.public_key().public_bytes(Encoding.X962,PublicFormat.UncompressedPoint)).decode()
        restore=client.post(f'/api/v1/devices/{data["traceback_device_id"]}/installations',json={**body,"public_key":rotated_public},headers=headers)
        assert restore.status_code==201,restore.text
        restore_data=restore.json()
        rotated=b64encode(rotated_key.sign(restore_data["challenge"].encode(),ec.ECDSA(hashes.SHA256()))).decode()
        assert client.post("/api/v1/installations/prove",json={"challenge_id":restore_data["enrollment_challenge_id"],"signature":rotated},headers=headers).status_code==200
        assert client.post(f'/api/v1/devices/{data["traceback_device_id"]}/installations',json=body,headers=headers).status_code==409
        dispute=client.post(f'/api/v1/devices/{data["traceback_device_id"]}/disputes',json={"reason":"I need a review of conflicting ownership evidence."},headers=headers)
        assert dispute.status_code==201
        passport=client.get(f'/api/v1/devices/{data["traceback_device_id"]}/passport',headers=headers)
        assert passport.status_code==200
        # Different user cannot read the device passport.
        other_start=client.post("/api/v1/auth/otp/challenges",json={"phone":"+1555"+str(secrets.randbelow(10000000)).zfill(7)}).json()
        other=client.post("/api/v1/auth/otp/verify",json={"challenge_id":other_start["challenge_id"],"code":other_start["development_code"]}).json()
        denied=client.get(f'/api/v1/devices/{data["traceback_device_id"]}/passport',headers={"Authorization":"Bearer "+other["access_token"]})
        assert denied.status_code==404
        other_headers={"Authorization":"Bearer "+other["access_token"]}
        other_mfa=client.post("/api/v1/auth/mfa/totp/enroll",headers=other_headers)
        assert other_mfa.status_code==201
        other_confirmed=client.post("/api/v1/auth/mfa/totp/confirm",headers=other_headers,json={"code":pyotp.TOTP(other_mfa.json()["secret"]).now()})
        assert other_confirmed.status_code==200
        assert client.post(f'/api/v1/devices/{data["traceback_device_id"]}/installations',json=body,headers=other_headers).status_code==404
        assert client.post(f'/api/v1/devices/{data["traceback_device_id"]}/identifiers/imei',json={"imei":"490154203237518"},headers=other_headers).status_code==404
        assert client.post(f'/api/v1/devices/{data["traceback_device_id"]}/disputes',json={"reason":"Unauthorized dispute attempt."},headers=other_headers).status_code==404
        recovery_code=client.post("/api/v1/auth/recovery-codes",headers=headers).json()["recovery_code"]
        recovered=client.post("/api/v1/auth/recovery",json={"phone":phone,"recovery_code":recovery_code})
        assert recovered.status_code==200
        assert client.post("/api/v1/auth/recovery",json={"phone":phone,"recovery_code":recovery_code}).status_code==401
