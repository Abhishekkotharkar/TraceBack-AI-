import base64,hashlib,hmac,secrets
from datetime import datetime,timedelta,timezone
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select,update
from sqlalchemy.ext.asyncio import AsyncSession
from pwdlib import PasswordHash
import jwt
from .config import settings
from .models import OtpChallenge,User,UserCredential,UserSession,RecoveryCode,DevicePermission,ConsentRecord,ApiAuditLog,SecurityEvent,UserRole,EnrollmentChallenge,DeviceInstallation,DeviceOwnership,DeviceKey,Device
from .repositories import IdentityRepository,DeviceRepository

password_hash=PasswordHash.recommended()

def encrypt_device_metadata(value:str)->str:
    from cryptography.fernet import Fernet
    key=base64.urlsafe_b64encode(hashlib.sha256(settings.device_data_key.encode()).digest())
    return Fernet(key).encrypt(value.encode()).decode()
def decrypt_device_metadata(value:str)->str:
    from cryptography.fernet import Fernet
    key=base64.urlsafe_b64encode(hashlib.sha256(settings.device_data_key.encode()).digest())
    return Fernet(key).decrypt(value.encode()).decode()
def keyed_identifier_hash(value:str)->str:
    return hmac.new(settings.device_data_key.encode(),b"traceback-imei-v1:"+value.encode(),hashlib.sha256).hexdigest()
def keyed_hash(purpose:str,value:str)->str:
    return hmac.new(settings.device_data_key.encode(),f"traceback:{purpose}:v1:".encode()+value.encode(),hashlib.sha256).hexdigest()
def digest(value:str)->str: return hmac.new(settings.otp_pepper.encode(),value.encode(),hashlib.sha256).hexdigest()
def access_token(user_id:UUID,session_id:UUID)->str:
    now=datetime.now(timezone.utc)
    return jwt.encode({"sub":str(user_id),"sid":str(session_id),"iat":now,"exp":now+timedelta(minutes=settings.access_token_minutes),"iss":"traceback-ai","aud":"traceback-api"},settings.token_signing_key,algorithm="HS256")
class IdentityService:
    def __init__(self,db:AsyncSession): self.db=db
    async def start_otp(self,phone:str)->tuple[UUID,str]:
        code=f"{secrets.randbelow(1_000_000):06d}"
        challenge=OtpChallenge(phone=phone,code_hash=digest(code),expires_at=datetime.now(timezone.utc)+timedelta(seconds=settings.otp_ttl_seconds))
        self.db.add(challenge);await self.db.flush()
        # Development-only delivery: returned by API only in explicit development mode.
        return challenge.id,code
    async def verify_otp(self,challenge_id:UUID,code:str):
        c=await self.db.scalar(select(OtpChallenge).where(OtpChallenge.id==challenge_id).with_for_update())
        now=datetime.now(timezone.utc)
        if not c or c.consumed_at or c.expires_at<=now or c.attempts>=settings.otp_max_attempts:
            raise HTTPException(400,"Invalid or expired challenge")
        c.attempts+=1
        if not hmac.compare_digest(c.code_hash,digest(code)):
            await self.db.flush()
            raise HTTPException(400,"Invalid or expired challenge")
        c.consumed_at=now
        repo=IdentityRepository(self.db);user=await repo.by_phone(c.phone)
        if user is None:
            user=repo.new_user(c.phone);await self.db.flush()
            user.credentials[0].verified_at=now
            self.db.add(UserRole(user_id=user.id,role="owner"))
        result=await self._session(user)
        result["profile_complete"]=await self.profile_complete(user)
        return result
    async def link_verified_phone(self,user:User,challenge_id:UUID,code:str):
        c=await self.db.scalar(select(OtpChallenge).where(OtpChallenge.id==challenge_id).with_for_update())
        now=datetime.now(timezone.utc)
        if not c or c.consumed_at or c.expires_at<=now or c.attempts>=settings.otp_max_attempts:
            raise HTTPException(400,"Invalid or expired challenge")
        c.attempts+=1
        if not hmac.compare_digest(c.code_hash,digest(code)):
            await self.db.flush()
            raise HTTPException(400,"Invalid or expired challenge")
        existing=await self.db.scalar(select(UserCredential).where(UserCredential.kind=="phone",UserCredential.subject==c.phone).with_for_update())
        if existing and existing.user_id!=user.id:
            raise HTTPException(409,"Phone number is already linked to another account")
        c.consumed_at=now
        if not existing:
            self.db.add(UserCredential(user_id=user.id,kind="phone",subject=c.phone,verified_at=now))
        elif existing.verified_at is None:
            existing.verified_at=now
        if user.unverified_phone==c.phone:
            user.unverified_phone=None
        await self.db.flush()
        return {"phone_verified":True}
    async def profile_complete(self,user:User)->bool:
        kinds=set((await self.db.scalars(select(UserCredential.kind).where(UserCredential.user_id==user.id))).all())
        return bool(user.display_name and {"email","password"}.issubset(kinds))
    async def complete_profile(self,user:User,name:str,email:str,password:str):
        from sqlalchemy import func
        if await self.profile_complete(user): raise HTTPException(409,"Account profile is already complete")
        existing=await self.db.scalar(select(UserCredential.id).where(UserCredential.kind=="email",func.lower(UserCredential.subject)==email))
        if existing: raise HTTPException(409,"Account profile cannot be completed with these details")
        user.display_name=name
        self.db.add_all([
            UserCredential(user_id=user.id,kind="email",subject=email,verified_at=None),
            UserCredential(user_id=user.id,kind="password",subject=password_hash.hash(password)),
        ])
        await self.db.flush()
        return {"profile_complete":True}
    async def recover(self,phone:str,code:str):
        user=await IdentityRepository(self.db).by_phone(phone)
        if user is None: raise HTTPException(401,"Recovery unavailable")
        row=await self.db.scalar(select(RecoveryCode).where(RecoveryCode.user_id==user.id,RecoveryCode.code_hash==digest(code),RecoveryCode.consumed_at.is_(None)).with_for_update())
        if not row: raise HTTPException(401,"Recovery unavailable")
        row.consumed_at=datetime.now(timezone.utc)
        return await self._session(user)
    async def _session(self,user:User, family_id=None):
        refresh=secrets.token_urlsafe(48);csrf=secrets.token_urlsafe(32)
        row=UserSession(user_id=user.id,family_id=family_id or __import__("uuid").uuid4(),refresh_hash=digest(refresh),access_hash=digest("pending"),csrf_hash=digest(csrf),expires_at=datetime.now(timezone.utc)+timedelta(days=settings.refresh_token_days))
        self.db.add(row);await self.db.flush()
        access=access_token(user.id,row.id);row.access_hash=digest(access)
        phone_verified=await self.db.scalar(select(UserCredential.id).where(UserCredential.user_id==user.id,UserCredential.kind=="phone",UserCredential.verified_at.is_not(None)).limit(1)) is not None
        return {"user_id":user.id,"session_id":row.id,"access_token":access,"refresh_token":refresh,"csrf_token":csrf,"token_type":"bearer","phone_verified":phone_verified}
    async def password_register(self,email:str,password:str,name:str|None=None,phone:str|None=None):
        email=email.strip().lower()
        exists=await self.db.scalar(select(UserCredential).where(UserCredential.kind=="email",UserCredential.subject==email))
        if exists: raise HTTPException(409,"Account cannot be created")
        user=User(display_name=name.strip() if name else None,unverified_phone=phone);user.credentials=[UserCredential(kind="email",subject=email,verified_at=None)]
        self.db.add(user);await self.db.flush()
        self.db.add(UserCredential(user_id=user.id,kind="password",subject=password_hash.hash(password)))
        self.db.add(UserRole(user_id=user.id,role="owner"))
        return await self._session(user)
    async def password_login(self,email:str,password:str):
        email=email.strip().lower()
        cred=await self.db.scalar(select(UserCredential).where(UserCredential.kind=="email",UserCredential.subject==email))
        password_cred=await self.db.scalar(select(UserCredential).where(UserCredential.user_id==cred.user_id,UserCredential.kind=="password")) if cred else None
        # Always perform Argon2 work to reduce account-enumeration timing.
        valid=password_hash.verify(password,password_cred.subject) if password_cred else password_hash.verify(password,password_hash.hash("not-the-password"))
        if not cred or not password_cred or not valid: raise HTTPException(401,"Invalid credentials")
        return await self._session(await self.db.get(User,cred.user_id))
    async def issue_recovery_code(self,user_id:UUID):
        code=secrets.token_urlsafe(18)
        self.db.add(RecoveryCode(user_id=user_id,code_hash=digest(code)));return code
class DeviceService:
    def __init__(self,db:AsyncSession): self.db=db
    async def register(self,user_id,label,platform,public_key,hardware_info):
        import base64,hashlib
        fingerprint=hashlib.sha256(base64.b64decode(public_key,validate=True)).hexdigest()
        duplicate=await self.db.scalar(select(DeviceKey).where(DeviceKey.fingerprint==fingerprint))
        if duplicate: raise HTTPException(409,"Installation key is already registered")
        device,installation=await DeviceRepository(self.db).register(user_id,label,platform,public_key,hardware_info)
        challenge=secrets.token_urlsafe(32)
        self.db.add(EnrollmentChallenge(device_id=device.id,installation_id=installation.id,challenge=challenge,expires_at=datetime.now(timezone.utc)+timedelta(minutes=5)))
        await self.db.flush()
        return {"user_id":user_id,"traceback_device_id":device.id,"installation_id":installation.id,"device_ownership_id":(await self.db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device.id,DeviceOwnership.ended_at.is_(None)))).id,"enrollment_challenge_id":(await self.db.scalar(select(EnrollmentChallenge).where(EnrollmentChallenge.device_id==device.id,EnrollmentChallenge.consumed_at.is_(None)))).id,"challenge":challenge,"activation_state":"pending_key_proof","passport_evidence":"self_declared"}
    async def prove_installation(self,user_id,challenge_id,signature_b64):
        import base64
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import hashes
        challenge=await self.db.scalar(select(EnrollmentChallenge).where(EnrollmentChallenge.id==challenge_id).with_for_update())
        now=datetime.now(timezone.utc)
        if not challenge or challenge.consumed_at or challenge.expires_at<=now: raise HTTPException(400,"Enrollment proof expired")
        owner=await self.db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==challenge.device_id,DeviceOwnership.user_id==user_id,DeviceOwnership.ended_at.is_(None)).with_for_update())
        if not owner: raise HTTPException(404,"Resource not found")
        key=await self.db.scalar(select(DeviceKey).where(DeviceKey.installation_id==challenge.installation_id,DeviceKey.status=="pending"))
        try:
            public=base64.b64decode(key.public_key,validate=True)
            signature=base64.b64decode(signature_b64,validate=True)
            ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),public).verify(signature,challenge.challenge.encode(),ec.ECDSA(hashes.SHA256()))
        except Exception: raise HTTPException(401,"Installation proof rejected")
        challenge.consumed_at=now
        prior_installations=select(DeviceInstallation.id).where(DeviceInstallation.device_id==challenge.device_id,DeviceInstallation.id!=challenge.installation_id)
        await self.db.execute(update(DeviceKey).where(DeviceKey.installation_id.in_(prior_installations),DeviceKey.status=="active").values(status="revoked"))
        await self.db.execute(update(DeviceInstallation).where(DeviceInstallation.device_id==challenge.device_id,DeviceInstallation.id!=challenge.installation_id,DeviceInstallation.status=="active").values(status="revoked"))
        key.status="active"
        installation=await self.db.get(DeviceInstallation,challenge.installation_id);installation.status="active"
        return {"traceback_device_id":challenge.device_id,"installation_id":installation.id,"device_ownership_id":owner.id,"activation_state":"active"}
    async def consent(self,user_id,installation_id,purpose,granted,request_id=""):
        from .models import DeviceInstallation,DeviceOwnership,SafeZone,ApiAuditLog
        # Location reads/uploads use this same lock so withdrawal takes effect
        # for every request that begins after the withdrawal transaction commits.
        await self.db.scalar(select(User.id).where(User.id==user_id).with_for_update())
        install=await self.db.scalar(select(DeviceInstallation).join(DeviceOwnership,DeviceInstallation.ownership_id==DeviceOwnership.id).where(DeviceInstallation.id==installation_id,DeviceInstallation.status=="active",DeviceOwnership.user_id==user_id,DeviceOwnership.ended_at.is_(None)))
        if not install: raise HTTPException(404,"Resource not found")
        now=datetime.now(timezone.utc)
        if not granted:
            await self.db.execute(update(DevicePermission).where(DevicePermission.installation_id==install.id,DevicePermission.purpose==purpose,DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None)).values(revoked_at=now))
            await self.db.execute(update(ConsentRecord).where(ConsentRecord.user_id==user_id,ConsentRecord.purpose==purpose,ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)).values(revoked_at=now))
            if purpose=="location":
                # Consent withdrawal immediately pauses all zones; granting
                # consent later never silently re-enables monitoring.
                await self.db.execute(update(SafeZone).where(SafeZone.owner_id==user_id,SafeZone.enabled.is_(True)).values(enabled=False,last_state="unknown",last_observed_at=None))
                self.db.add(ApiAuditLog(request_id=request_id,action="safe_zone.paused_consent_revoked",actor_id=user_id))
        # Product consent is independent of Android's OS permission. A consent
        # grant must never be interpreted as evidence that Android permission
        # is currently allowed. Withdrawal still revokes this installation's
        # permission record so location access stops immediately.
        if purpose != "location":
            self.db.add(DevicePermission(installation_id=install.id,purpose=purpose,granted_at=now if granted else None,revoked_at=None if granted else now))
        await self.db.flush()
        self.db.add(ConsentRecord(user_id=user_id,purpose=purpose,granted_at=now if granted else None,revoked_at=None if granted else now))
        return {"installation_id":installation_id,"purpose":purpose,"granted":granted}

    async def report_permission_state(self,user_id,installation_id,purpose,granted,request_id=""):
        from .models import DeviceInstallation,DeviceOwnership,DeviceKey,ApiAuditLog
        await self.db.scalar(select(User.id).where(User.id==user_id).with_for_update())
        install=await self.db.scalar(
            select(DeviceInstallation)
            .join(DeviceOwnership,DeviceInstallation.ownership_id==DeviceOwnership.id)
            .join(DeviceKey,DeviceKey.installation_id==DeviceInstallation.id)
            .where(
                DeviceInstallation.id==installation_id,
                DeviceInstallation.status=="active",
                DeviceOwnership.user_id==user_id,
                DeviceOwnership.ended_at.is_(None),
                DeviceKey.status=="active",
            )
        )
        if not install: raise HTTPException(404,"Resource not found")
        now=datetime.now(timezone.utc)
        await self.db.execute(
            update(DevicePermission)
            .where(DevicePermission.installation_id==install.id,DevicePermission.purpose==purpose,DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        if granted:
            self.db.add(DevicePermission(installation_id=install.id,purpose=purpose,granted_at=now,revoked_at=None))
        self.db.add(ApiAuditLog(request_id=request_id,action=f"device_permission.location.{'granted' if granted else 'revoked'}",actor_id=user_id))
        await self.db.flush()
        return {"installation_id":installation_id,"purpose":purpose,"granted":granted}
