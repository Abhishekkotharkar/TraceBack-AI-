from contextlib import asynccontextmanager
import asyncio
from uuid import UUID,uuid4
from fastapi import FastAPI,Depends,Header,HTTPException,Request,Response,Query
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession
import structlog,hmac
from .config import settings
from .db import SessionLocal,engine
from .logging_config import configure_logging
from .schemas import OtpStart,OtpVerify,RecoveryVerify,DeviceCreate,ConsentInput,UserOutput,DeviceOutput,EmailRegister,ProfileComplete,PasswordLogin,EnrollmentProof,ManualImeiInput,LocationReport,RecoveryCaseCreate,TotpCode,OwnershipTransferCreate,OwnershipTransferAccept,OwnershipTransferComplete,RetailerAccountCreate,RetailerVerificationRequest,RetailerDeviceCheck,DisputeResolution,RecoveryCaseUpdate,OwnershipEvidenceCreate,OwnershipEvidenceReview,TrustedContactInvite,EmergencyRescueCreate,ProtectionPreferenceUpdate
from .services import IdentityService,DeviceService,digest,access_token,keyed_hash,decrypt_device_metadata,encrypt_device_metadata
from .models import UserSession,User,UserCredential,UserRole,Device,DeviceOwnership,ApiAuditLog,SecurityEvent,OwnershipDispute,HardwareIdentifier,Location,LocationEvent,DeviceTelemetry,DeviceInstallation,DevicePermission,DeviceKey,ConsentRecord,DevicePassport,LostDeviceCase,RecoveryEvent,MfaFactor,OwnershipTransfer,RetailerVerificationToken,RetailerAccount,OwnershipEvidence,TrustedContactGrant,EmergencyRescueShare,ProtectionPreference,RecoveryCode,Notification
from .security import principal,rate_limit,client_ip,require_role
from sqlalchemy import select,update,delete
from pydantic import BaseModel,Field
from datetime import datetime,timezone,timedelta
from sqlalchemy import cast,desc,func,select
from geoalchemy2 import Geometry,WKTElement
from .location_security import location_signature_payload

configure_logging()
log=structlog.get_logger()
redis=Redis.from_url(settings.redis_url,decode_responses=True)

async def rescue_retention_loop():
    while True:
        await asyncio.sleep(300)
        try:
            now=datetime.now(timezone.utc)
            async with SessionLocal() as db:
                async with db.begin():
                    await db.execute(delete(EmergencyRescueShare).where(EmergencyRescueShare.expires_at<=now))
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("rescue_retention_cleanup_failed")

@asynccontextmanager
async def lifespan(app:FastAPI):
    cleanup=asyncio.create_task(rescue_retention_loop())
    try: yield
    finally:
        cleanup.cancel()
        try: await cleanup
        except asyncio.CancelledError: pass
        await redis.aclose();await engine.dispose()

app=FastAPI(title="TraceBack AI API",version="0.4.0",description="Owner-authorized device identity, recovery and protection API. Platform reporting and emergency delivery remain best-effort and integration-dependent.",lifespan=lifespan)
async def db_session():
    async with SessionLocal() as db:
        async with db.begin(): yield db
async def current_user(actor=Depends(principal)): return actor[0]

async def require_verified_phone(user:User,db:AsyncSession):
    verified=await db.scalar(select(UserCredential.id).where(UserCredential.user_id==user.id,UserCredential.kind=="phone",UserCredential.verified_at.is_not(None)))
    if not verified: raise HTTPException(403,"Verified mobile number required")

def require_fresh_mfa(request:Request):
    session=getattr(request.state,"session",None)
    verified_at=getattr(session,"mfa_verified_at",None) if session else None
    if not verified_at or (datetime.now(timezone.utc)-verified_at).total_seconds()>300:
        raise HTTPException(403,"Fresh MFA verification required")

async def require_owner_step_up(request:Request,user:User,db:AsyncSession):
    factor=await db.scalar(select(MfaFactor.id).where(MfaFactor.user_id==user.id,MfaFactor.confirmed_at.is_not(None)))
    if factor:
        require_fresh_mfa(request)
        return
    created_at=getattr(getattr(request.state,"session",None),"created_at",None)
    if not created_at or (datetime.now(timezone.utc)-created_at).total_seconds()>300:
        raise HTTPException(403,"Recent authentication required; enroll MFA for sensitive recovery actions")

async def account_security_snapshot(user_id:UUID,db:AsyncSession):
    factor=await db.scalar(select(MfaFactor.id).where(MfaFactor.user_id==user_id,MfaFactor.confirmed_at.is_not(None)))
    recovery_count=await db.scalar(select(func.count(RecoveryCode.id)).where(RecoveryCode.user_id==user_id,RecoveryCode.consumed_at.is_(None)))
    count=int(recovery_count or 0)
    return {"mfa_enabled":bool(factor),"unused_recovery_codes":count,"backup_recovery_ready":count>0}

@app.middleware("http")
async def request_context(request:Request,call_next):
    rid=request.headers.get("X-Request-ID")
    try: rid=str(UUID(rid)) if rid else str(uuid4())
    except ValueError: rid=str(uuid4())
    request.state.request_id=rid
    structlog.contextvars.bind_contextvars(request_id=rid)
    response=await call_next(request);response.headers["X-Request-ID"]=rid
    structlog.contextvars.clear_contextvars()
    return response

@app.exception_handler(Exception)
async def unhandled(request:Request,exc:Exception):
    log.exception("unhandled_error",path=request.url.path)
    return JSONResponse(status_code=500,content={"error":{"code":"internal_error","message":"Request failed","request_id":request.headers.get("X-Request-ID")}})

@app.get("/health/live")
async def live(): return {"status":"ok"}

@app.get("/health/ready")
async def ready(db:AsyncSession=Depends(db_session)):
    await db.execute(select(1));await redis.ping()
    return {"status":"ready"}

@app.post("/api/v1/auth/otp/challenges",status_code=202)
async def start_otp(body:OtpStart,request:Request,db:AsyncSession=Depends(db_session)):
    await rate_limit(request, "otp_send",account=body.phone,limit=5,window=3600)
    count=await redis.incr(f"otp:{digest(body.phone)}")
    if count==1: await redis.expire(f"otp:{digest(body.phone)}",3600)
    if count>5: raise HTTPException(429,"Try again later")
    challenge,code=await IdentityService(db).start_otp(body.phone)
    result={"challenge_id":challenge,"expires_in":settings.otp_ttl_seconds}
    if settings.environment=="development": result["development_code"]=code
    return result

@app.post("/api/v1/auth/phone-link/challenges",status_code=202)
async def start_phone_link(body:OtpStart,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    if settings.environment!="development":
        raise HTTPException(503,"Phone verification delivery is not configured for this environment")
    await require_owner_step_up(request,user,db)
    await rate_limit(request,"phone_link_send",account=str(user.id),limit=5,window=3600)
    await rate_limit(request,"phone_link_send_phone",account=body.phone,limit=5,window=3600)
    count=await redis.incr(f"otp:{digest(body.phone)}")
    if count==1: await redis.expire(f"otp:{digest(body.phone)}",3600)
    if count>5: raise HTTPException(429,"Try again later")
    challenge,code=await IdentityService(db).start_otp(body.phone)
    await redis.setex(f"phone-link:{challenge}",settings.otp_ttl_seconds,str(user.id))
    return {"challenge_id":challenge,"expires_in":settings.otp_ttl_seconds,"development_code":code}

@app.post("/api/v1/auth/phone-link/verify")
async def verify_phone_link(body:OtpVerify,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await require_owner_step_up(request,user,db)
    await rate_limit(request,"phone_link_verify",account=str(user.id),limit=5,window=300)
    challenge_owner=await redis.get(f"phone-link:{body.challenge_id}")
    if challenge_owner!=str(user.id): raise HTTPException(400,"Invalid or expired challenge")
    result=await IdentityService(db).link_verified_phone(user,body.challenge_id,body.code)
    await redis.delete(f"phone-link:{body.challenge_id}")
    db.add(ApiAuditLog(request_id=request.state.request_id,action="auth.phone_linked",actor_id=user.id))
    return result

@app.post("/api/v1/auth/otp/verify")
async def verify_otp(body:OtpVerify,request:Request,db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"otp_verify",account=str(body.challenge_id),limit=5,window=300)
    return await IdentityService(db).verify_otp(body.challenge_id,body.code)

@app.put("/api/v1/auth/profile",status_code=200)
async def complete_phone_profile(body:ProfileComplete,request:Request,actor:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    user=await db.get(User,actor.id)
    if not user: raise HTTPException(401,"Invalid session")
    await rate_limit(request,"profile_complete",account=str(user.id),limit=5,window=3600)
    await require_verified_phone(user,db)
    result=await IdentityService(db).complete_profile(user,body.name,body.email,body.password)
    db.add(ApiAuditLog(request_id=request.state.request_id,action="auth.profile_completed",actor_id=user.id))
    return result

@app.post("/api/v1/auth/register/email",status_code=201)
async def register_email(body:EmailRegister,request:Request,response:Response,db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"registration",account=body.email,limit=5,window=3600)
    result=await IdentityService(db).password_register(body.email,body.password,body.name,body.phone)
    set_session_cookies(response,result)
    return result

@app.post("/api/v1/auth/login")
async def password_login(body:PasswordLogin,request:Request,response:Response,db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"login",account=body.email,limit=10,window=900)
    result=await IdentityService(db).password_login(body.email,body.password)
    set_session_cookies(response,result)
    return result

def set_session_cookies(response:Response,result:dict):
    response.set_cookie("access_token",result["access_token"],max_age=settings.access_token_minutes*60,httponly=True,secure=settings.environment!="development",samesite="lax",path="/")
    response.set_cookie("refresh_token",result["refresh_token"],max_age=settings.refresh_token_days*86400,httponly=True,secure=settings.environment!="development",samesite="strict",path="/api/v1/auth")

@app.post("/api/v1/auth/refresh")
async def refresh(request:Request,response:Response,body:dict|None=None,db:AsyncSession=Depends(db_session)):
    from datetime import datetime,timezone
    from .models import SecurityEvent
    token=(body or {}).get("refresh_token") or request.cookies.get("refresh_token","")
    row=await db.scalar(select(UserSession).where(UserSession.refresh_hash==digest(token)).with_for_update())
    now=datetime.now(timezone.utc)
    if not row or row.revoked_at or row.expires_at<=now:
        if row:
            await db.execute(update(UserSession).where(UserSession.family_id==row.family_id).values(revoked_at=now))
            db.add(SecurityEvent(event_type="refresh_reuse",subject_hash=digest(str(row.user_id))))
        raise HTTPException(401,"Invalid session")
    row.revoked_at=now
    result=await IdentityService(db)._session(await db.get(User,row.user_id),family_id=row.family_id)
    set_session_cookies(response,result)
    return result

@app.post("/api/v1/auth/logout")
async def logout(response:Response,request:Request,actor=Depends(principal),db:AsyncSession=Depends(db_session)):
    from datetime import datetime,timezone
    session=request.state.session
    session.revoked_at=datetime.now(timezone.utc)
    secure=settings.environment!="development"
    response.delete_cookie("access_token",httponly=True,secure=secure,samesite="lax",path="/")
    response.delete_cookie("refresh_token",httponly=True,secure=secure,samesite="strict",path="/api/v1/auth")
    return {"status":"logged_out"}

@app.post("/api/v1/auth/logout-all")
async def logout_all(user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await db.execute(update(UserSession).where(UserSession.user_id==user.id,UserSession.revoked_at.is_(None)).values(revoked_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc)))
    return {"status":"all_sessions_revoked"}

@app.post("/api/v1/auth/google")
async def google_oidc(body:dict,request:Request,db:AsyncSession=Depends(db_session)):
    if not settings.google_client_id: raise HTTPException(503,"Google sign-in is not configured")
    await rate_limit(request,"login_google",limit=10,window=900)
    import jwt
    from jwt import PyJWKClient
    try:
        client=PyJWKClient("https://www.googleapis.com/oauth2/v3/certs")
        signing=client.get_signing_key_from_jwt(body["id_token"]).key
        claims=jwt.decode(body["id_token"],signing,algorithms=["RS256"],audience=settings.google_client_id,issuer=["https://accounts.google.com","accounts.google.com"])
        if not claims.get("sub") or not claims.get("email_verified"): raise ValueError("unverified")
    except Exception:
        raise HTTPException(401,"Invalid identity assertion")
    # Do not link/merge accounts based on email. Linking requires authenticated flow.
    from .models import UserCredential
    cred=await db.scalar(select(UserCredential).where(UserCredential.kind=="google",UserCredential.subject==claims["sub"]))
    if not cred: raise HTTPException(409,"Google identity must be linked from an authenticated account")
    result=await IdentityService(db)._session(await db.get(User,cred.user_id));set_session_cookies(Response, result) if False else None
    return result

@app.post("/api/v1/auth/recovery")
async def recover(body:RecoveryVerify,request:Request,db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"account_recovery",account=body.phone,limit=5,window=900)
    return await IdentityService(db).recover(body.phone,body.recovery_code)

@app.post("/api/v1/auth/recovery-codes",status_code=201)
async def create_recovery_code(request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await require_owner_step_up(request,user,db)
    await rate_limit(request,"account_recovery",account=str(user.id),limit=5,window=3600)
    code=await IdentityService(db).issue_recovery_code(user.id)
    return {"recovery_code":code,"warning":"Store this code securely. It is shown once."}

@app.get("/api/v1/auth/security-status")
async def account_security_status(request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"account_security_status",account=str(user.id),limit=60,window=3600)
    status=await account_security_snapshot(user.id,db)
    status["as_of"]=datetime.now(timezone.utc)
    db.add(ApiAuditLog(request_id=request.state.request_id,action="auth.security_status_read",actor_id=user.id))
    return status

@app.post("/api/v1/auth/mfa/totp/enroll",status_code=201)
async def enroll_totp(request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    import pyotp
    authenticated_at=getattr(getattr(request.state,"session",None),"created_at",None)
    if not authenticated_at or (datetime.now(timezone.utc)-authenticated_at).total_seconds()>300:
        raise HTTPException(403,"Fresh account authentication required to enroll MFA")
    await rate_limit(request,"mfa_enroll",account=str(user.id),limit=5,window=3600)
    row=await db.scalar(select(MfaFactor).where(MfaFactor.user_id==user.id).with_for_update())
    if row and row.confirmed_at: raise HTTPException(409,"An MFA factor is already enrolled")
    secret=pyotp.random_base32()
    expires=datetime.now(timezone.utc)+timedelta(minutes=5)
    if row: row.secret_encrypted=encrypt_device_metadata(secret);row.enrollment_expires_at=expires
    else: db.add(MfaFactor(user_id=user.id,secret_encrypted=encrypt_device_metadata(secret),enrollment_expires_at=expires))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="auth.mfa_enrollment_started",actor_id=user.id))
    return {"secret":secret,"otpauth_uri":pyotp.TOTP(secret).provisioning_uri(name=str(user.id),issuer_name="TraceBack AI"),"expires_at":expires}

@app.post("/api/v1/auth/mfa/totp/confirm")
async def confirm_totp(body:TotpCode,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    import pyotp
    await rate_limit(request,"mfa_verify",account=str(user.id),limit=5,window=300)
    row=await db.scalar(select(MfaFactor).where(MfaFactor.user_id==user.id).with_for_update())
    if not row or row.confirmed_at or not row.enrollment_expires_at or row.enrollment_expires_at<=datetime.now(timezone.utc): raise HTTPException(400,"MFA enrollment is unavailable")
    secret=decrypt_device_metadata(row.secret_encrypted)
    totp=pyotp.TOTP(secret);current_counter=int(datetime.now(timezone.utc).timestamp()//totp.interval)
    counter=next((candidate for candidate in (current_counter,current_counter-1,current_counter+1) if hmac.compare_digest(totp.generate_otp(candidate),body.code)),None)
    if counter is None or (row.last_totp_counter is not None and counter<=row.last_totp_counter):
        raise HTTPException(401,"MFA code is invalid or already used")
    row.last_totp_counter=counter
    row.confirmed_at=datetime.now(timezone.utc)
    row.enrollment_expires_at=None
    request.state.session.mfa_verified_at=row.confirmed_at
    db.add(ApiAuditLog(request_id=request.state.request_id,action="auth.mfa_enrolled",actor_id=user.id))
    return {"enabled":True,"verified_at":row.confirmed_at}

@app.post("/api/v1/auth/mfa/totp/verify")
async def verify_totp_step_up(body:TotpCode,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    import pyotp
    await rate_limit(request,"mfa_verify",account=str(user.id),limit=5,window=300)
    row=await db.scalar(select(MfaFactor).where(MfaFactor.user_id==user.id,MfaFactor.confirmed_at.is_not(None)).with_for_update())
    if not row: raise HTTPException(404,"MFA factor is not configured")
    totp=pyotp.TOTP(decrypt_device_metadata(row.secret_encrypted));now=datetime.now(timezone.utc);current_counter=int(now.timestamp()//totp.interval)
    counter=next((candidate for candidate in (current_counter,current_counter-1,current_counter+1) if hmac.compare_digest(totp.generate_otp(candidate),body.code)),None)
    if counter is None or (row.last_totp_counter is not None and counter<=row.last_totp_counter):
        raise HTTPException(401,"MFA code is invalid or already used")
    row.last_totp_counter=counter;request.state.session.mfa_verified_at=now
    db.add(ApiAuditLog(request_id=request.state.request_id,action="auth.mfa_step_up",actor_id=user.id))
    return {"verified":True,"verified_at":now,"fresh_for_seconds":300}

@app.post("/api/v1/devices",status_code=201,response_model=DeviceOutput)
async def create_device(body:DeviceCreate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"device_registration",account=str(user.id),limit=10,window=3600)
    await require_verified_phone(user,db)
    result=await DeviceService(db).register(user.id,body.label,body.platform,body.public_key,body.hardware_info)
    db.add(ApiAuditLog(request_id=request.state.request_id,action="device.enrolled",actor_id=user.id))
    return result

@app.post("/api/v1/installations/prove")
async def prove_installation(body:EnrollmentProof,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    return await DeviceService(db).prove_installation(user.id,body.challenge_id,body.signature)

@app.post("/api/v1/devices/{device_id}/installations",status_code=201)
async def restore_installation(device_id:UUID,body:DeviceCreate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"device_registration",account=str(user.id),device=str(device_id),limit=10,window=3600)
    await require_verified_phone(user,db)
    current=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not current: raise HTTPException(404,"Resource not found")
    device=await db.get(Device,device_id)
    if body.platform!=device.platform: raise HTTPException(409,"Platform does not match registered device")
    from .models import DeviceInstallation,DeviceKey,EnrollmentChallenge
    from .services import secrets as _secrets
    installation=DeviceInstallation(device_id=device_id,ownership_id=current.id,status="pending");db.add(installation);await db.flush()
    import base64,hashlib
    raw=base64.b64decode(body.public_key,validate=True)
    fingerprint=hashlib.sha256(raw).hexdigest()
    if await db.scalar(select(DeviceKey.id).where(DeviceKey.fingerprint==fingerprint)):
        raise HTTPException(409,"Installation key is already registered")
    key=DeviceKey(installation_id=installation.id,public_key=body.public_key,fingerprint=fingerprint,status="pending")
    db.add(key);challenge=_secrets.token_urlsafe(32)
    enrollment=EnrollmentChallenge(device_id=device_id,installation_id=installation.id,challenge=challenge,expires_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc)+__import__("datetime").timedelta(minutes=5))
    db.add(enrollment)
    await db.flush()
    return {"traceback_device_id":device_id,"installation_id":installation.id,"device_ownership_id":current.id,"enrollment_challenge_id":enrollment.id,"challenge":challenge,"activation_state":"pending_key_proof"}

@app.get("/api/v1/devices")
async def list_devices(user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    rows=(await db.execute(select(Device,DeviceOwnership).join(DeviceOwnership,Device.id==DeviceOwnership.device_id).where(DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))).all()
    return [{"id":d.id,"label":d.label,"platform":d.platform,"ownership_epoch":o.epoch} for d,o in rows]

@app.post("/api/v1/installations/{installation_id}/consents")
async def set_consent(installation_id:UUID,body:ConsentInput,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    return await DeviceService(db).consent(user.id,installation_id,body.purpose,body.granted)

@app.post("/api/v1/devices/{device_id}/locations",status_code=201)
async def report_location(device_id:UUID,body:LocationReport,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"device_location",account=str(user.id),device=str(device_id),limit=120,window=3600)
    now=datetime.now(timezone.utc)
    observed=body.observed_at if body.observed_at.tzinfo else body.observed_at.replace(tzinfo=timezone.utc)
    if observed>now+timedelta(minutes=5) or observed<now-timedelta(hours=24): raise HTTPException(422,"Location observation time is outside the accepted window")
    row=(await db.execute(select(Device,DeviceOwnership,DeviceInstallation,DeviceKey).join(DeviceOwnership,DeviceOwnership.device_id==Device.id).join(DeviceInstallation,DeviceInstallation.device_id==Device.id).join(DeviceKey,DeviceKey.installation_id==DeviceInstallation.id).where(Device.id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None),DeviceInstallation.id==body.installation_id,DeviceInstallation.status=="active",DeviceKey.status=="active",DeviceOwnership.epoch==body.ownership_epoch))).first()
    if not row: raise HTTPException(404,"Resource not found")
    device,ownership,installation,key=row
    permission=await db.scalar(select(DevicePermission.id).where(DevicePermission.installation_id==installation.id,DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None)).order_by(desc(DevicePermission.granted_at)))
    consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)).order_by(desc(ConsentRecord.granted_at)))
    if not permission or not consent: raise HTTPException(403,"Location consent is required")
    import base64
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes
    try:
        public=base64.b64decode(key.public_key,validate=True)
        public_key=ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),public)
        public_key.verify(base64.b64decode(body.signature,validate=True),location_signature_payload(body),ec.ECDSA(hashes.SHA256()))
    except Exception: raise HTTPException(401,"Installation signature is invalid")
    db.add(Location(device_id=device.id,installation_id=installation.id,ownership_epoch=ownership.epoch,point=WKTElement(f"POINT({body.longitude} {body.latitude})",srid=4326),observed_at=observed,accuracy_m=body.accuracy_m,source="fused"))
    db.add(DeviceTelemetry(device_id=device.id,installation_id=installation.id,ownership_epoch=ownership.epoch,battery_percent=body.battery_percent,charging=body.charging,network_type=body.network_type,observed_at=observed))
    db.add(LocationEvent(device_id=device.id,event_type="location_received"))
    await db.execute(__import__("sqlalchemy").delete(Location).where(Location.device_id==device.id,Location.observed_at<now-timedelta(days=settings.location_history_days)))
    await db.execute(__import__("sqlalchemy").delete(DeviceTelemetry).where(DeviceTelemetry.device_id==device.id,DeviceTelemetry.observed_at<now-timedelta(days=settings.location_history_days)))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="location.reading_ingested",actor_id=user.id))
    await db.flush()
    return {"status":"accepted","observed_at":observed,"received_at":now,"retention_days":settings.location_history_days}

@app.get("/api/v1/devices/{device_id}/locations")
async def get_locations(device_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session),limit:int=Query(default=50,ge=1,le=200)):
    await rate_limit(request,"device_location_read",account=str(user.id),device=str(device_id),limit=60,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))
    if not owner: raise HTTPException(404,"Resource not found")
    point_geometry=cast(Location.point,Geometry(srid=4326))
    rows=(await db.execute(select(Location,func.ST_Y(point_geometry).label("latitude"),func.ST_X(point_geometry).label("longitude")).where(Location.device_id==device_id,Location.ownership_epoch==owner.epoch,Location.observed_at>=datetime.now(timezone.utc)-timedelta(days=settings.location_history_days)).order_by(desc(Location.observed_at)).limit(limit))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="location.history_read",actor_id=user.id))
    now=datetime.now(timezone.utc)
    telemetry=(await db.execute(select(DeviceTelemetry).where(DeviceTelemetry.device_id==device_id,DeviceTelemetry.ownership_epoch==owner.epoch).order_by(desc(DeviceTelemetry.observed_at)).limit(1))).scalar_one_or_none()
    return {"items":[{"latitude":lat,"longitude":lon,"accuracy_m":loc.accuracy_m,"observed_at":loc.observed_at,"received_at":loc.received_at,"source":loc.source,"fresh":(now-loc.observed_at).total_seconds()<=settings.location_stale_after_seconds} for loc,lat,lon in rows],"latest_telemetry":None if not telemetry else {"battery_percent":telemetry.battery_percent,"charging":telemetry.charging,"network_type":telemetry.network_type,"observed_at":telemetry.observed_at,"fresh":(now-telemetry.observed_at).total_seconds()<=settings.location_stale_after_seconds},"retention_days":settings.location_history_days}

class LostModeInput(BaseModel):
    enabled: bool

@app.put("/api/v1/devices/{device_id}/lost-mode")
async def set_lost_mode(device_id:UUID,body:LostModeInput,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await require_owner_step_up(request,user,db)
    await rate_limit(request,"lost_mode",account=str(user.id),device=str(device_id),limit=5,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==device_id).with_for_update())
    if not passport: raise HTTPException(404,"Resource not found")
    passport.status="lost" if body.enabled else "registered"
    db.add(ApiAuditLog(request_id=request.state.request_id,action="device.lost_mode_changed",actor_id=user.id))
    await db.flush()
    return {"device_id":device_id,"enabled":body.enabled,"status":"requested","acknowledged":False,"message":"The server state is saved; a device acknowledgement is not available until it reconnects and synchronizes."}

@app.get("/api/v1/devices/{device_id}/passport")
async def passport(device_id:UUID,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    row=await db.execute(select(Device,DeviceOwnership,DevicePassport).join(DeviceOwnership,DeviceOwnership.device_id==Device.id).join(DevicePassport,DevicePassport.device_id==Device.id).where(Device.id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))
    pair=row.first()
    if not pair: raise HTTPException(404,"Resource not found")
    d,o,passport_row=pair
    return {"device_id":d.id,"label":d.label,"platform":d.platform,"ownership_epoch":o.epoch,"evidence_level":passport_row.evidence_level,"status":passport_row.status,"legal_title_verified":False}

class DeviceDisputeInput(BaseModel):
    reason: str = Field(min_length=10,max_length=240)

@app.post("/api/v1/devices/{device_id}/disputes",status_code=201)
async def report_ownership_dispute(device_id:UUID,body:DeviceDisputeInput,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    dispute=OwnershipDispute(device_id=device_id,reporter_id=user.id,reason=encrypt_device_metadata(body.reason),state="open")
    db.add(dispute);await db.flush()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="device.ownership_dispute_reported",actor_id=user.id))
    return {"dispute_id":dispute.id,"status":"open"}

@app.post("/api/v1/devices/{device_id}/ownership-evidence",status_code=201)
async def submit_ownership_evidence(device_id:UUID,body:OwnershipEvidenceCreate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    require_fresh_mfa(request)
    await rate_limit(request,"ownership_evidence",account=str(user.id),device=str(device_id),limit=5,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    evidence=OwnershipEvidence(device_id=device_id,owner_id=user.id,ownership_epoch=owner.epoch,document_type=body.document_type,owner_statement_encrypted=encrypt_device_metadata(body.statement),status="pending")
    db.add(evidence);await db.flush()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="ownership.evidence_submitted",actor_id=user.id))
    return {"evidence_id":evidence.id,"status":"pending_review","evidence_level":"self_declared","legal_title_verified":False}

@app.get("/api/v1/devices/{device_id}/ownership-evidence")
async def list_ownership_evidence(device_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))
    if not owner: raise HTTPException(404,"Resource not found")
    rows=(await db.scalars(select(OwnershipEvidence).where(OwnershipEvidence.device_id==device_id,OwnershipEvidence.owner_id==user.id,OwnershipEvidence.ownership_epoch==owner.epoch).order_by(desc(OwnershipEvidence.submitted_at)))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="ownership.evidence_status_read",actor_id=user.id))
    return [{"evidence_id":row.id,"document_type":row.document_type,"status":row.status,"submitted_at":row.submitted_at,"reviewed_at":row.reviewed_at,"evidence_level":"document_reviewed" if row.status=="reviewed" else "self_declared","legal_title_verified":False} for row in rows]

@app.get("/api/v1/admin/ownership-evidence")
async def list_admin_ownership_evidence(request:Request,actor=Depends(require_role("admin")),db:AsyncSession=Depends(db_session)):
    user,roles=actor;require_fresh_mfa(request)
    await rate_limit(request,"admin_ownership_evidence",account=str(user.id),limit=60,window=3600)
    rows=(await db.scalars(select(OwnershipEvidence).where(OwnershipEvidence.status=="pending").order_by(OwnershipEvidence.submitted_at).limit(100))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="admin.ownership_evidence_queue_read",actor_id=user.id))
    return [{"evidence_id":row.id,"device_id":row.device_id,"document_type":row.document_type,"ownership_epoch":row.ownership_epoch,"submitted_at":row.submitted_at} for row in rows]

@app.get("/api/v1/admin/ownership-evidence/{evidence_id}")
async def get_admin_ownership_evidence(evidence_id:UUID,request:Request,actor=Depends(require_role("admin")),db:AsyncSession=Depends(db_session)):
    user,roles=actor;require_fresh_mfa(request)
    await rate_limit(request,"admin_ownership_evidence",account=str(user.id),limit=60,window=3600)
    row=await db.scalar(select(OwnershipEvidence).where(OwnershipEvidence.id==evidence_id,OwnershipEvidence.status=="pending"))
    if not row: raise HTTPException(404,"Pending evidence not found")
    db.add(ApiAuditLog(request_id=request.state.request_id,action="admin.ownership_evidence_read",actor_id=user.id))
    return {"evidence_id":row.id,"device_id":row.device_id,"document_type":row.document_type,"owner_statement":decrypt_device_metadata(row.owner_statement_encrypted),"submitted_at":row.submitted_at,"legal_title_verified":False}

@app.post("/api/v1/admin/ownership-evidence/{evidence_id}/review")
async def review_admin_ownership_evidence(evidence_id:UUID,body:OwnershipEvidenceReview,request:Request,actor=Depends(require_role("admin")),db:AsyncSession=Depends(db_session)):
    user,roles=actor;require_fresh_mfa(request)
    await rate_limit(request,"admin_ownership_evidence",account=str(user.id),limit=30,window=3600)
    row=await db.scalar(select(OwnershipEvidence).where(OwnershipEvidence.id==evidence_id,OwnershipEvidence.status=="pending").with_for_update())
    if not row: raise HTTPException(404,"Pending evidence not found")
    if body.decision=="reviewed" and not body.original_document_inspected: raise HTTPException(422,"A reviewer must attest that the original document was inspected")
    current=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==row.device_id,DeviceOwnership.user_id==row.owner_id,DeviceOwnership.epoch==row.ownership_epoch,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not current: raise HTTPException(409,"Evidence is stale after an ownership change")
    row.status=body.decision;row.reviewed_at=datetime.now(timezone.utc);row.reviewer_id=user.id
    row.review_reference_encrypted=encrypt_device_metadata(body.review_reference)
    row.review_note_encrypted=encrypt_device_metadata(body.review_note)
    if body.decision=="reviewed":
        passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==row.device_id).with_for_update())
        if passport: passport.evidence_level="document_reviewed"
    db.add(ApiAuditLog(request_id=request.state.request_id,action="admin.ownership_evidence_reviewed",actor_id=user.id))
    return {"evidence_id":row.id,"status":row.status,"evidence_level":"document_reviewed" if row.status=="reviewed" else "self_declared","legal_title_verified":False}

@app.post("/api/v1/devices/{device_id}/transfers",status_code=201)
async def create_transfer_invitation(device_id:UUID,body:OwnershipTransferCreate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    import secrets
    require_fresh_mfa(request)
    await require_verified_phone(user,db)
    await rate_limit(request,"ownership_transfer",account=str(user.id),device=str(device_id),limit=5,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==device_id).with_for_update())
    if not passport: raise HTTPException(404,"Resource not found")
    if passport.status=="lost": raise HTTPException(409,"Lost or stolen status must be resolved before transfer")
    open_dispute=await db.scalar(select(OwnershipDispute.id).where(OwnershipDispute.device_id==device_id,OwnershipDispute.state=="open").limit(1))
    if open_dispute: raise HTTPException(409,"An ownership dispute is open")
    now=datetime.now(timezone.utc)
    open_transfer=await db.scalar(select(OwnershipTransfer.id).where(OwnershipTransfer.device_id==device_id,OwnershipTransfer.state.in_(("pending","buyer_confirmed")),OwnershipTransfer.expires_at>now).with_for_update())
    if open_transfer: raise HTTPException(409,"A transfer invitation is already pending")
    target=keyed_hash("transfer-phone",body.buyer_phone)
    invite=secrets.token_urlsafe(40)
    challenge=secrets.token_urlsafe(32)
    transfer=OwnershipTransfer(device_id=device_id,seller_id=user.id,source_epoch=owner.epoch,buyer_phone_hash=target,method=body.method,invite_hash=digest(invite),possession_challenge=challenge,state="pending",expires_at=now+timedelta(hours=24))
    db.add(transfer);await db.flush()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="ownership.transfer_invited",actor_id=user.id))
    return {"transfer_id":transfer.id,"invitation_token":invite,"expires_at":transfer.expires_at,"qr_payload":f"traceback://transfer/{invite}","buyer_phone_required":True,"state":"pending"}

@app.post("/api/v1/ownership-transfers/accept")
async def accept_transfer_invitation(body:OwnershipTransferAccept,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await require_verified_phone(user,db)
    await rate_limit(request,"ownership_transfer",account=str(user.id),limit=5,window=3600)
    verified_phones=(await db.scalars(select(UserCredential.subject).where(UserCredential.user_id==user.id,UserCredential.kind=="phone",UserCredential.verified_at.is_not(None)))).all()
    target_hashes={keyed_hash("transfer-phone",phone) for phone in verified_phones}
    transfer=await db.scalar(select(OwnershipTransfer).where(OwnershipTransfer.invite_hash==digest(body.invitation_token)).with_for_update())
    now=datetime.now(timezone.utc)
    if not transfer or transfer.state!="pending" or transfer.expires_at<=now or transfer.seller_id==user.id or transfer.buyer_phone_hash not in target_hashes:
        raise HTTPException(404,"Transfer invitation is unavailable")
    transfer.buyer_id=user.id;transfer.accepted_at=now;transfer.state="buyer_confirmed"
    db.add(ApiAuditLog(request_id=request.state.request_id,action="ownership.transfer_buyer_accepted",actor_id=user.id))
    return {"transfer_id":transfer.id,"state":transfer.state,"device_possession_challenge":transfer.possession_challenge,"expires_at":transfer.expires_at,"seller_confirmation_required":True}

@app.post("/api/v1/ownership-transfers/complete")
async def complete_transfer(body:OwnershipTransferComplete,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    import base64
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes
    require_fresh_mfa(request)
    await rate_limit(request,"ownership_transfer",account=str(user.id),limit=5,window=3600)
    transfer=await db.scalar(select(OwnershipTransfer).where(OwnershipTransfer.id==body.transfer_id,OwnershipTransfer.seller_id==user.id).with_for_update())
    now=datetime.now(timezone.utc)
    if not transfer or transfer.state!="buyer_confirmed" or not transfer.buyer_id or transfer.expires_at<=now:
        raise HTTPException(409,"Transfer is not ready to complete")
    buyer_phone_hashes={keyed_hash("transfer-phone",phone) for phone in (await db.scalars(select(UserCredential.subject).where(UserCredential.user_id==transfer.buyer_id,UserCredential.kind=="phone",UserCredential.verified_at.is_not(None)))).all()}
    if transfer.buyer_phone_hash not in buyer_phone_hashes: raise HTTPException(409,"Buyer verification is no longer valid")
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==transfer.device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(409,"Seller no longer owns this device")
    passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==transfer.device_id).with_for_update())
    dispute=await db.scalar(select(OwnershipDispute.id).where(OwnershipDispute.device_id==transfer.device_id,OwnershipDispute.state=="open").limit(1))
    if not passport or passport.status=="lost" or dispute: raise HTTPException(409,"Device status prevents transfer")
    row=(await db.execute(select(DeviceKey).join(DeviceInstallation,DeviceKey.installation_id==DeviceInstallation.id).where(DeviceInstallation.device_id==transfer.device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DeviceKey.status=="active"))).first()
    if not row: raise HTTPException(409,"Active device possession proof is unavailable")
    key=row[0]
    proof=f"traceback-transfer-v1:{transfer.id}:{transfer.possession_challenge}:{transfer.buyer_id}:{owner.epoch}".encode()
    try:
        public=base64.b64decode(key.public_key,validate=True)
        signature=base64.b64decode(body.signature,validate=True)
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),public).verify(signature,proof,ec.ECDSA(hashes.SHA256()))
    except Exception: raise HTTPException(401,"Device possession proof is invalid")
    owner.ended_at=now
    new_owner=DeviceOwnership(device_id=transfer.device_id,user_id=transfer.buyer_id,epoch=owner.epoch+1,started_at=now)
    db.add(new_owner);await db.flush()
    await db.execute(update(DeviceKey).where(DeviceKey.installation_id.in_(select(DeviceInstallation.id).where(DeviceInstallation.ownership_id==owner.id)),DeviceKey.status.in_(("active","pending"))).values(status="revoked"))
    await db.execute(update(DeviceInstallation).where(DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status.in_(("active","pending"))).values(status="revoked"))
    transfer.state="completed";transfer.completed_at=now;transfer.target_epoch=new_owner.epoch
    passport.status="registered";passport.evidence_level="self_declared"
    db.add(ApiAuditLog(request_id=request.state.request_id,action="ownership.transfer_completed",actor_id=user.id))
    return {"transfer_id":transfer.id,"device_id":transfer.device_id,"state":"completed","new_ownership_epoch":new_owner.epoch,"completed_at":now,"receipt_id":transfer.id,"new_owner_reenrollment_required":True}

@app.get("/api/v1/ownership-transfers/{transfer_id}/receipt")
async def transfer_receipt(transfer_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    transfer=await db.scalar(select(OwnershipTransfer).where(OwnershipTransfer.id==transfer_id,((OwnershipTransfer.seller_id==user.id)|(OwnershipTransfer.buyer_id==user.id))))
    if not transfer or transfer.state!="completed": raise HTTPException(404,"Receipt not found")
    db.add(ApiAuditLog(request_id=request.state.request_id,action="ownership.transfer_receipt_read",actor_id=user.id))
    return {"receipt_id":transfer.id,"device_id":transfer.device_id,"source_epoch":transfer.source_epoch,"target_epoch":transfer.target_epoch,"method":transfer.method,"completed_at":transfer.completed_at,"counterparty":"redacted","legal_title_verified":False}

@app.post("/api/v1/devices/{device_id}/transfers/{transfer_id}/cancel")
async def cancel_transfer_invitation(device_id:UUID,transfer_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    require_fresh_mfa(request)
    await rate_limit(request,"ownership_transfer",account=str(user.id),device=str(device_id),limit=10,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    transfer=await db.scalar(select(OwnershipTransfer).where(OwnershipTransfer.id==transfer_id,OwnershipTransfer.device_id==device_id,OwnershipTransfer.seller_id==user.id,OwnershipTransfer.state.in_(("pending","buyer_confirmed"))).with_for_update())
    if not transfer: raise HTTPException(404,"Pending transfer not found")
    transfer.state="cancelled"
    db.add(ApiAuditLog(request_id=request.state.request_id,action="ownership.transfer_cancelled",actor_id=user.id))
    return {"transfer_id":transfer.id,"state":"cancelled"}

@app.post("/api/v1/devices/{device_id}/recovery-cases",status_code=201)
async def create_recovery_case(device_id:UUID,body:RecoveryCaseCreate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"recovery_case",account=str(user.id),device=str(device_id),limit=5,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    case=LostDeviceCase(device_id=device_id,owner_id=user.id,state="open")
    db.add(case);await db.flush()
    # Case narrative is encrypted; never copy it into an audit log.
    from .services import encrypt_device_metadata
    db.add(RecoveryEvent(case_id=case.id,kind=body.report_type,details=encrypt_device_metadata(body.summary)))
    if body.report_type in {"lost","stolen"}:
        passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==device_id).with_for_update())
        if passport: passport.status="lost"
    db.add(ApiAuditLog(request_id=request.state.request_id,action="recovery.case_created",actor_id=user.id))
    return {"case_id":case.id,"device_id":device_id,"state":"open","report_type":body.report_type,"created_at":datetime.now(timezone.utc),"agency_notified":False}

@app.get("/api/v1/recovery-cases")
async def list_recovery_cases(request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    rows=(await db.execute(select(LostDeviceCase,Device.label,RecoveryEvent.kind).join(Device,Device.id==LostDeviceCase.device_id).outerjoin(RecoveryEvent,RecoveryEvent.case_id==LostDeviceCase.id).where(LostDeviceCase.owner_id==user.id).order_by(desc(LostDeviceCase.id)).limit(100))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="recovery.cases_read",actor_id=user.id))
    return [{"case_id":case.id,"device_id":case.device_id,"device_label":label,"state":case.state,"report_type":kind} for case,label,kind in rows]

@app.patch("/api/v1/recovery-cases/{case_id}")
async def update_recovery_case(case_id:UUID,body:RecoveryCaseUpdate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    case=await db.scalar(select(LostDeviceCase).join(DeviceOwnership,DeviceOwnership.device_id==LostDeviceCase.device_id).where(LostDeviceCase.id==case_id,LostDeviceCase.owner_id==user.id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not case: raise HTTPException(404,"Recovery case not found")
    case.state=body.state
    if body.state=="recovered":
        other_lost=await db.scalar(select(LostDeviceCase.id).join(RecoveryEvent,RecoveryEvent.case_id==LostDeviceCase.id).where(LostDeviceCase.device_id==case.device_id,LostDeviceCase.id!=case.id,LostDeviceCase.state.in_(("open","reviewing")),RecoveryEvent.kind.in_(("lost","stolen"))).limit(1))
        if not other_lost:
            passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==case.device_id).with_for_update())
            if passport and passport.status=="lost": passport.status="registered"
    db.add(ApiAuditLog(request_id=request.state.request_id,action="recovery.case_state_changed",actor_id=user.id))
    await db.flush()
    return {"case_id":case.id,"state":case.state}

@app.post("/api/v1/trusted-contacts",status_code=201)
async def invite_trusted_contact(body:TrustedContactInvite,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await require_owner_step_up(request,user,db)
    if body.contact_user_id==user.id: raise HTTPException(422,"A different account is required")
    await rate_limit(request,"trusted_contact_write",account=str(user.id),limit=10,window=3600)
    if not await db.get(User,body.contact_user_id): raise HTTPException(404,"Contact account is unavailable")
    row=await db.scalar(select(TrustedContactGrant).where(TrustedContactGrant.owner_id==user.id,TrustedContactGrant.contact_user_id==body.contact_user_id).with_for_update())
    now=datetime.now(timezone.utc);expires=now+timedelta(days=body.expires_in_days)
    if row and row.status=="accepted" and row.revoked_at is None and row.expires_at>now:
        raise HTTPException(409,"An active contact grant already exists")
    if row:
        row.status="invited";row.scope="rescue";row.expires_at=expires;row.accepted_at=None;row.revoked_at=None
    else:
        row=TrustedContactGrant(owner_id=user.id,contact_user_id=body.contact_user_id,scope="rescue",status="invited",expires_at=expires)
        db.add(row)
    db.add(Notification(user_id=body.contact_user_id,kind="trusted_contact_invitation"))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="trusted_contact.invited",actor_id=user.id))
    await db.flush()
    return {"contact_id":row.id,"status":row.status,"scope":row.scope,"expires_at":row.expires_at,"contact_identity_disclosed":False}

@app.get("/api/v1/trusted-contacts")
async def list_trusted_contacts(request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"trusted_contact_read",account=str(user.id),limit=60,window=3600)
    rows=(await db.scalars(select(TrustedContactGrant).where(TrustedContactGrant.owner_id==user.id).order_by(TrustedContactGrant.created_at.desc()).limit(100))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="trusted_contact.listed",actor_id=user.id))
    return [{"contact_id":row.id,"status":row.status,"scope":row.scope,"expires_at":row.expires_at,"accepted_at":row.accepted_at,"revoked":row.revoked_at is not None} for row in rows]

@app.get("/api/v1/trusted-contacts/invitations")
async def list_contact_invitations(request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"trusted_contact_read",account=str(user.id),limit=60,window=3600)
    now=datetime.now(timezone.utc)
    rows=(await db.scalars(select(TrustedContactGrant).where(TrustedContactGrant.contact_user_id==user.id,TrustedContactGrant.status=="invited",TrustedContactGrant.revoked_at.is_(None),TrustedContactGrant.expires_at>now).order_by(TrustedContactGrant.created_at.desc()).limit(50))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="trusted_contact.invitations_read",actor_id=user.id))
    return [{"contact_id":row.id,"inviter_user_id":row.owner_id,"scope":row.scope,"expires_at":row.expires_at,"status":row.status} for row in rows]

@app.post("/api/v1/trusted-contacts/{contact_id}/accept")
async def accept_trusted_contact(contact_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"trusted_contact_write",account=str(user.id),limit=20,window=3600)
    row=await db.scalar(select(TrustedContactGrant).where(TrustedContactGrant.id==contact_id,TrustedContactGrant.contact_user_id==user.id,TrustedContactGrant.status=="invited",TrustedContactGrant.revoked_at.is_(None),TrustedContactGrant.expires_at>datetime.now(timezone.utc)).with_for_update())
    if not row: raise HTTPException(404,"Invitation is unavailable")
    row.status="accepted";row.accepted_at=datetime.now(timezone.utc)
    db.add(ApiAuditLog(request_id=request.state.request_id,action="trusted_contact.accepted",actor_id=user.id))
    await db.flush()
    return {"contact_id":row.id,"status":"accepted","scope":row.scope,"expires_at":row.expires_at}

@app.delete("/api/v1/trusted-contacts/{contact_id}")
async def revoke_trusted_contact(contact_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await require_owner_step_up(request,user,db)
    await rate_limit(request,"trusted_contact_write",account=str(user.id),limit=10,window=3600)
    now=datetime.now(timezone.utc)
    row=await db.scalar(select(TrustedContactGrant).where(TrustedContactGrant.id==contact_id,TrustedContactGrant.owner_id==user.id,TrustedContactGrant.revoked_at.is_(None)).with_for_update())
    if not row: raise HTTPException(404,"Contact grant is unavailable")
    row.revoked_at=now;row.status="revoked"
    await db.execute(update(EmergencyRescueShare).where(EmergencyRescueShare.contact_grant_id==row.id,EmergencyRescueShare.revoked_at.is_(None)).values(revoked_at=now))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="trusted_contact.revoked",actor_id=user.id))
    return {"contact_id":row.id,"status":"revoked","access_revoked":True}

@app.post("/api/v1/emergency-rescues",status_code=201)
async def create_emergency_rescue(body:EmergencyRescueCreate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await require_owner_step_up(request,user,db)
    await rate_limit(request,"emergency_rescue",account=str(user.id),device=str(body.device_id),limit=5,window=3600)
    if len(set(body.contact_ids))!=len(body.contact_ids): raise HTTPException(422,"Contact selections must be unique")
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==body.device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    device=await db.get(Device,body.device_id)
    if not owner or not device: raise HTTPException(404,"Resource not found")
    now=datetime.now(timezone.utc)
    grants=(await db.scalars(select(TrustedContactGrant).where(TrustedContactGrant.id.in_(body.contact_ids),TrustedContactGrant.owner_id==user.id,TrustedContactGrant.status=="accepted",TrustedContactGrant.scope=="rescue",TrustedContactGrant.revoked_at.is_(None),TrustedContactGrant.expires_at>now).with_for_update())).all()
    if len(grants)!=len(body.contact_ids): raise HTTPException(403,"Every selected contact must have an active accepted grant")
    snapshot={"device_label":device.label,"created_at":now.isoformat(),"expires_at":(now+timedelta(hours=1)).isoformat(),"message":body.message,"emergency_dispatch":False,"location":None}
    if body.include_last_location:
        permission=(await db.execute(select(DevicePermission.id).join(DeviceInstallation,DeviceInstallation.id==DevicePermission.installation_id).where(DeviceInstallation.device_id==device.id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None)).order_by(desc(DevicePermission.granted_at)).limit(1))).scalar_one_or_none()
        consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)).order_by(desc(ConsentRecord.granted_at)).limit(1))
        if not permission or not consent: raise HTTPException(403,"Active location permission and consent are required to share a location")
        geometry=cast(Location.point,Geometry(srid=4326))
        latest=(await db.execute(select(Location,func.ST_Y(geometry),func.ST_X(geometry)).where(Location.device_id==device.id,Location.ownership_epoch==owner.epoch).order_by(desc(Location.observed_at)).limit(1))).first()
        if latest:
            loc,latitude,longitude=latest
            snapshot["location"]={"latitude":latitude,"longitude":longitude,"accuracy_m":loc.accuracy_m,"observed_at":loc.observed_at.isoformat(),"received_at":loc.received_at.isoformat(),"fresh":(now-loc.observed_at).total_seconds()<=settings.location_stale_after_seconds}
    case_id=None
    if body.create_recovery_case:
        case=LostDeviceCase(device_id=device.id,owner_id=user.id,state="open")
        db.add(case);await db.flush();case_id=case.id
        db.add(RecoveryEvent(case_id=case.id,kind="emergency_rescue",details=encrypt_device_metadata("User-initiated emergency rescue request; no emergency service was contacted.")))
    lost_mode_requested=False
    if body.activate_lost_mode:
        passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==device.id).with_for_update())
        if passport:
            passport.status="lost";lost_mode_requested=True
            if case_id:
                db.add(RecoveryEvent(case_id=case_id,kind="lost",details=encrypt_device_metadata("Owner requested Lost Mode; OS lock and device acknowledgement are not guaranteed.")))
    shares=[]
    for grant in grants:
        share=EmergencyRescueShare(owner_id=user.id,contact_user_id=grant.contact_user_id,device_id=device.id,contact_grant_id=grant.id,ownership_epoch=owner.epoch,snapshot_encrypted=encrypt_device_metadata(__import__("json").dumps(snapshot,separators=(",",":"),ensure_ascii=True)),expires_at=now+timedelta(hours=1))
        db.add(share);await db.flush();shares.append(share)
        db.add(Notification(user_id=grant.contact_user_id,kind="emergency_rescue_snapshot"))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="emergency_rescue.created",actor_id=user.id))
    return {"rescue_ids":[share.id for share in shares],"case_id":case_id,"status":"shared","expires_at":now+timedelta(hours=1),"lost_mode":{"requested":lost_mode_requested,"acknowledged":False},"dispatch_contacted":False,"delivery":"in_app_queue_only"}

@app.get("/api/v1/emergency-rescues/inbox")
async def emergency_rescue_inbox(request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"emergency_rescue_read",account=str(user.id),limit=60,window=3600)
    now=datetime.now(timezone.utc)
    rows=(await db.scalars(select(EmergencyRescueShare).join(TrustedContactGrant,TrustedContactGrant.id==EmergencyRescueShare.contact_grant_id).join(DeviceOwnership,DeviceOwnership.device_id==EmergencyRescueShare.device_id).where(EmergencyRescueShare.contact_user_id==user.id,EmergencyRescueShare.revoked_at.is_(None),EmergencyRescueShare.expires_at>now,TrustedContactGrant.status=="accepted",TrustedContactGrant.revoked_at.is_(None),TrustedContactGrant.expires_at>now,DeviceOwnership.user_id==EmergencyRescueShare.owner_id,DeviceOwnership.epoch==EmergencyRescueShare.ownership_epoch,DeviceOwnership.ended_at.is_(None)).order_by(EmergencyRescueShare.created_at.desc()).limit(50))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="emergency_rescue.inbox_read",actor_id=user.id))
    return [{"rescue_id":row.id,"created_at":row.created_at,"expires_at":row.expires_at,"opened":row.first_read_at is not None} for row in rows]

@app.get("/api/v1/emergency-rescues/{rescue_id}")
async def read_emergency_rescue(rescue_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"emergency_rescue_read",account=str(user.id),limit=20,window=3600)
    now=datetime.now(timezone.utc)
    row=await db.scalar(select(EmergencyRescueShare).join(TrustedContactGrant,TrustedContactGrant.id==EmergencyRescueShare.contact_grant_id).join(DeviceOwnership,DeviceOwnership.device_id==EmergencyRescueShare.device_id).where(EmergencyRescueShare.id==rescue_id,EmergencyRescueShare.contact_user_id==user.id,EmergencyRescueShare.revoked_at.is_(None),EmergencyRescueShare.expires_at>now,TrustedContactGrant.status=="accepted",TrustedContactGrant.revoked_at.is_(None),TrustedContactGrant.expires_at>now,DeviceOwnership.user_id==EmergencyRescueShare.owner_id,DeviceOwnership.epoch==EmergencyRescueShare.ownership_epoch,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not row: raise HTTPException(404,"Rescue share is unavailable")
    row.first_read_at=row.first_read_at or now
    db.add(ApiAuditLog(request_id=request.state.request_id,action="emergency_rescue.read",actor_id=user.id))
    return {"rescue_id":row.id,"snapshot":__import__("json").loads(decrypt_device_metadata(row.snapshot_encrypted)),"expires_at":row.expires_at,"owner_identity_disclosed":False,"dispatch_contacted":False}

@app.delete("/api/v1/emergency-rescues/{rescue_id}")
async def revoke_emergency_rescue(rescue_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"emergency_rescue_write",account=str(user.id),limit=20,window=3600)
    now=datetime.now(timezone.utc)
    row=await db.scalar(select(EmergencyRescueShare).where(EmergencyRescueShare.id==rescue_id,EmergencyRescueShare.owner_id==user.id,EmergencyRescueShare.revoked_at.is_(None)).with_for_update())
    if not row: raise HTTPException(404,"Rescue share is unavailable")
    row.revoked_at=now
    db.add(ApiAuditLog(request_id=request.state.request_id,action="emergency_rescue.revoked",actor_id=user.id))
    return {"rescue_id":row.id,"status":"revoked"}

@app.get("/api/v1/devices/{device_id}/protection-health")
async def protection_health(device_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"protection_health",account=str(user.id),device=str(device_id),limit=60,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))
    if not owner: raise HTTPException(404,"Resource not found")
    latest_permission=(await db.scalars(select(DevicePermission).join(DeviceInstallation,DeviceInstallation.id==DevicePermission.installation_id).where(DeviceInstallation.device_id==device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DevicePermission.purpose=="location").order_by(desc(DevicePermission.granted_at)).limit(1))).first()
    consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)).limit(1))
    telemetry=await db.scalar(select(DeviceTelemetry).where(DeviceTelemetry.device_id==device_id,DeviceTelemetry.ownership_epoch==owner.epoch).order_by(desc(DeviceTelemetry.observed_at)).limit(1))
    last_location=await db.scalar(select(Location).where(Location.device_id==device_id,Location.ownership_epoch==owner.epoch).order_by(desc(Location.observed_at)).limit(1))
    factor=await db.scalar(select(MfaFactor).where(MfaFactor.user_id==user.id,MfaFactor.confirmed_at.is_not(None)))
    recovery_count=await db.scalar(select(func.count(RecoveryCode.id)).where(RecoveryCode.user_id==user.id,RecoveryCode.consumed_at.is_(None)))
    now=datetime.now(timezone.utc)
    db.add(ApiAuditLog(request_id=request.state.request_id,action="device.protection_health_read",actor_id=user.id))
    return {"device_id":device_id,"ownership_epoch":owner.epoch,"location_consent_active":bool(consent and latest_permission and latest_permission.granted_at and not latest_permission.revoked_at),"os_permission_status":"unknown_until_client_report","battery_restriction_status":"unknown_until_client_report","tracking_availability":"best_effort_permission_and_network_dependent","mfa_enabled":bool(factor),"unused_recovery_codes":int(recovery_count or 0),"backup_recovery_ready":bool(recovery_count),"last_successful_sync":last_location.received_at if last_location else None,"last_location_observed_at":last_location.observed_at if last_location else None,"telemetry":{"battery_percent":telemetry.battery_percent,"observed_at":telemetry.observed_at} if telemetry else None,"freshness_seconds":settings.location_stale_after_seconds,"hardware_shutdown_or_reset_prevention":False,"as_of":now}

@app.get("/api/v1/devices/{device_id}/protection-preferences")
async def get_protection_preferences(device_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"protection_preferences_read",account=str(user.id),device=str(device_id),limit=60,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))
    if not owner: raise HTTPException(404,"Resource not found")
    row=await db.scalar(select(ProtectionPreference).where(ProtectionPreference.device_id==device_id,ProtectionPreference.owner_id==user.id,ProtectionPreference.ownership_epoch==owner.epoch))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="device.protection_preferences_read",actor_id=user.id))
    return {"device_id":device_id,"separation_enabled":row.separation_enabled if row else False,"travel_guard_enabled":row.travel_guard_enabled if row else False,"battery_alert_threshold":row.battery_alert_threshold if row else 15,"safe_zones":"local_only","ble_runtime":"disabled_pending_platform_safety_validation"}

@app.put("/api/v1/devices/{device_id}/protection-preferences")
async def set_protection_preferences(device_id:UUID,body:ProtectionPreferenceUpdate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"protection_preferences",account=str(user.id),device=str(device_id),limit=30,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    row=await db.scalar(select(ProtectionPreference).where(ProtectionPreference.device_id==device_id,ProtectionPreference.owner_id==user.id).with_for_update())
    if row and row.ownership_epoch!=owner.epoch:
        row.separation_enabled=False;row.travel_guard_enabled=False;row.ownership_epoch=owner.epoch
    if not row:
        row=ProtectionPreference(owner_id=user.id,device_id=device_id,ownership_epoch=owner.epoch);db.add(row)
    row.separation_enabled=body.separation_enabled;row.travel_guard_enabled=body.travel_guard_enabled;row.battery_alert_threshold=body.battery_alert_threshold
    db.add(ApiAuditLog(request_id=request.state.request_id,action="device.protection_preferences_changed",actor_id=user.id))
    await db.flush()
    return {"device_id":device_id,"separation_enabled":row.separation_enabled,"travel_guard_enabled":row.travel_guard_enabled,"battery_alert_threshold":row.battery_alert_threshold,"safe_zones":"local_only","ble_runtime":"disabled_pending_platform_safety_validation"}

@app.get("/api/v1/devices/{device_id}/ownership-history")
async def ownership_history(device_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    current=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))
    if not current: raise HTTPException(404,"Resource not found")
    transfer_count=await db.scalar(select(func.count(DeviceOwnership.id)).where(DeviceOwnership.device_id==device_id,DeviceOwnership.ended_at.is_not(None)))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="device.ownership_history_read",actor_id=user.id))
    # Prior owner identities, dates and prior-epoch location history are private.
    return {"current_epoch":current.epoch,"prior_transfer_count":transfer_count or 0}

@app.get("/api/v1/devices/{device_id}/evidence-export")
async def export_recovery_evidence(device_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))
    if not owner: raise HTTPException(404,"Resource not found")
    device=await db.get(Device,device_id)
    passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==device_id))
    geometry=cast(Location.point,Geometry(srid=4326))
    locations=(await db.execute(select(Location,func.ST_Y(geometry),func.ST_X(geometry)).where(Location.device_id==device_id,Location.ownership_epoch==owner.epoch).order_by(desc(Location.observed_at)).limit(100))).all()
    cases=(await db.scalars(select(LostDeviceCase).where(LostDeviceCase.device_id==device_id,LostDeviceCase.owner_id==user.id))).all()
    imei_rows=(await db.scalars(select(HardwareIdentifier).where(HardwareIdentifier.device_id==device_id,HardwareIdentifier.kind=="imei"))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="device.evidence_exported",actor_id=user.id))
    prior_transfer_count=await db.scalar(select(func.count(DeviceOwnership.id)).where(DeviceOwnership.device_id==device_id,DeviceOwnership.ended_at.is_not(None)))
    return {"device":{"id":str(device.id),"label":device.label,"platform":device.platform,"ownership_epoch":owner.epoch},"passport":{"evidence_level":passport.evidence_level if passport else "unknown","status":passport.status if passport else "unknown","legal_title_verified":False},"ownership_history":{"current_epoch":owner.epoch,"prior_transfer_count":prior_transfer_count or 0},"saved_locations":[{"latitude":lat,"longitude":lon,"accuracy_m":loc.accuracy_m,"observed_at":loc.observed_at,"received_at":loc.received_at} for loc,lat,lon in locations],"recovery_cases":[{"case_id":str(case.id),"state":case.state} for case in cases],"imei_records":[{"masked_value":item.value_masked,"source":item.source,"verification":"checksum_only"} for item in imei_rows],"limitations":["Evidence is account-submitted and is not legal title or law-enforcement confirmation.","Consumer application cannot report location after app removal or factory reset.","Previous owner's export does not include any later owner's location."]}

@app.post("/api/v1/devices/{device_id}/identifiers/imei",status_code=201)
async def register_manual_imei(device_id:UUID,body:ManualImeiInput,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    require_fresh_mfa(request)
    await rate_limit(request,"imei_registration",account=str(user.id),device=str(device_id),limit=10,window=3600)
    await require_verified_phone(user,db)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    value_hash=keyed_hash("imei",body.imei)
    statement=pg_insert(HardwareIdentifier).values(device_id=device_id,kind="imei",value_masked=f"***********{body.imei[-4:]}",value_encrypted=encrypt_device_metadata(body.imei),value_hash=value_hash,source="manual").on_conflict_do_nothing(index_elements=["device_id","kind","value_hash"]).returning(HardwareIdentifier.id)
    identifier_id=(await db.execute(statement)).scalar_one_or_none()
    if not identifier_id: raise HTTPException(409,"This IMEI is already registered to the device")
    db.add(ApiAuditLog(request_id=request.state.request_id,action="device.imei_registered",actor_id=user.id))
    return {"identifier_id":identifier_id,"kind":"imei","masked_value":f"***********{body.imei[-4:]}","source":"manual","verification":"checksum_only","legal_title_verified":False}

@app.get("/api/v1/devices/{device_id}/identifiers/imei")
async def list_owner_imeis(device_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"imei_read",account=str(user.id),device=str(device_id),limit=20,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))
    if not owner: raise HTTPException(404,"Resource not found")
    items=(await db.scalars(select(HardwareIdentifier).where(HardwareIdentifier.device_id==device_id,HardwareIdentifier.kind=="imei").order_by(HardwareIdentifier.id))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="device.imei_records_read",actor_id=user.id))
    return [{"identifier_id":item.id,"masked_value":item.value_masked,"source":item.source,"verification":"checksum_only","legal_title_verified":False} for item in items]

@app.post("/api/v1/devices/{device_id}/retailer-verification-tokens",status_code=201)
async def create_retailer_verification_token(device_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    import secrets
    require_fresh_mfa(request)
    await rate_limit(request,"retailer_verification_token",account=str(user.id),device=str(device_id),limit=10,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    token=secrets.token_urlsafe(40);now=datetime.now(timezone.utc)
    record=RetailerVerificationToken(device_id=device_id,owner_id=user.id,ownership_epoch=owner.epoch,token_hash=digest(token),expires_at=now+timedelta(minutes=10))
    db.add(record);await db.flush()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="retailer.status_token_issued",actor_id=user.id))
    return {"token_id":record.id,"token":token,"expires_at":record.expires_at,"single_use":True,"qr_payload":f"traceback://device-check/{token}"}

@app.post("/api/v1/retailer/accounts",status_code=201)
async def create_retailer_account(body:RetailerAccountCreate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    row=await db.scalar(select(RetailerAccount).where(RetailerAccount.user_id==user.id))
    if row: raise HTTPException(409,"Retailer application already exists")
    account=RetailerAccount(user_id=user.id,business_name=body.business_name.strip(),status="pending")
    db.add(account)
    if not await db.scalar(select(UserRole.id).where(UserRole.user_id==user.id,UserRole.role=="retailer")):
        db.add(UserRole(user_id=user.id,role="retailer"))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="retailer.application_created",actor_id=user.id))
    await db.flush()
    return {"status":"pending","business_name":account.business_name,"external_verification":"not_performed"}

@app.get("/api/v1/retailer/account")
async def get_retailer_account(user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    account=await db.scalar(select(RetailerAccount).where(RetailerAccount.user_id==user.id))
    if not account: return {"status":"not_registered","business_name":None,"verified_at":None}
    return {"status":account.status,"business_name":account.business_name,"verified_at":account.verified_at,"external_verification":"not_performed"}

@app.get("/api/v1/admin/retailers/pending")
async def list_pending_retailers(request:Request,actor=Depends(require_role("admin")),db:AsyncSession=Depends(db_session)):
    user,roles=actor;require_fresh_mfa(request)
    await rate_limit(request,"admin_retailer_verification",account=str(user.id),limit=60,window=3600)
    rows=(await db.scalars(select(RetailerAccount).where(RetailerAccount.status=="pending").order_by(RetailerAccount.id).limit(100))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="admin.pending_retailers_read",actor_id=user.id))
    return [{"retailer_user_id":row.user_id,"business_name":row.business_name,"status":row.status} for row in rows]

@app.put("/api/v1/admin/retailers/{retailer_user_id}/verification")
async def verify_retailer(retailer_user_id:UUID,body:RetailerVerificationRequest,request:Request,actor=Depends(require_role("admin")),db:AsyncSession=Depends(db_session)):
    user,roles=actor;require_fresh_mfa(request)
    await rate_limit(request,"admin_retailer_verification",account=str(user.id),limit=30,window=3600)
    account=await db.scalar(select(RetailerAccount).where(RetailerAccount.user_id==retailer_user_id).with_for_update())
    if not account: raise HTTPException(404,"Retailer application not found")
    account.status="verified" if body.approved else "rejected"
    account.verified_at=datetime.now(timezone.utc) if body.approved else None
    db.add(ApiAuditLog(request_id=request.state.request_id,action="retailer.verification_decided",actor_id=user.id))
    return {"status":account.status,"verified_at":account.verified_at,"basis":"manual administrative review","reason_recorded":True}

@app.post("/api/v1/retailer/device-checks")
async def retailer_device_check(body:RetailerDeviceCheck,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"retailer_device_check",account=str(user.id),limit=20,window=3600)
    account=await db.scalar(select(RetailerAccount).where(RetailerAccount.user_id==user.id,RetailerAccount.status=="verified"))
    if not account: raise HTTPException(403,"Verified retailer account required")
    token=await db.scalar(select(RetailerVerificationToken).where(RetailerVerificationToken.token_hash==digest(body.token),RetailerVerificationToken.consumed_at.is_(None),RetailerVerificationToken.expires_at>datetime.now(timezone.utc)).with_for_update())
    if not token: raise HTTPException(404,"Verification authorization is unavailable")
    active_owner=await db.scalar(select(DeviceOwnership.id).where(DeviceOwnership.device_id==token.device_id,DeviceOwnership.user_id==token.owner_id,DeviceOwnership.epoch==token.ownership_epoch,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not active_owner:
        token.consumed_at=datetime.now(timezone.utc)
        raise HTTPException(404,"Verification authorization is unavailable")
    token.consumed_at=datetime.now(timezone.utc)
    legacy=(await db.scalars(select(HardwareIdentifier).where(HardwareIdentifier.device_id==token.device_id,HardwareIdentifier.kind=="imei",HardwareIdentifier.value_hash.is_(None),HardwareIdentifier.value_encrypted.is_not(None)).with_for_update())).all()
    seen=set((await db.scalars(select(HardwareIdentifier.value_hash).where(HardwareIdentifier.device_id==token.device_id,HardwareIdentifier.kind=="imei",HardwareIdentifier.value_hash.is_not(None)))).all())
    for item in legacy:
        try: recovered=decrypt_device_metadata(item.value_encrypted)
        except Exception: continue
        if len(recovered)==15 and recovered.isdigit():
            candidate=keyed_hash("imei",recovered)
            if candidate not in seen: item.value_hash=candidate;seen.add(candidate)
    matched=await db.scalar(select(HardwareIdentifier.id).where(HardwareIdentifier.device_id==token.device_id,HardwareIdentifier.kind=="imei",HardwareIdentifier.value_hash==keyed_hash("imei",body.imei)))
    result={"match":bool(matched),"status":"no_match","message":"No matching IMEI was found for this owner-authorized check.","owner_identity_disclosed":False,"location_disclosed":False,"clean_title_claimed":False,"referral_id":None}
    if matched:
        passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==token.device_id))
        open_dispute=await db.scalar(select(OwnershipDispute.id).where(OwnershipDispute.device_id==token.device_id,OwnershipDispute.state=="open").limit(1))
        pending=await db.scalar(select(OwnershipTransfer.id).where(OwnershipTransfer.device_id==token.device_id,OwnershipTransfer.state.in_(("pending","buyer_confirmed")),OwnershipTransfer.expires_at>datetime.now(timezone.utc)).limit(1))
        flagged=bool(open_dispute or pending or (passport and passport.status=="lost"))
        result.update({"status":"review_required" if flagged else "no_report_recorded","message":"A reported concern requires human review." if flagged else "No report was recorded at check time; this is not proof of clean title."})
        if flagged and body.escalate:
            dispute=OwnershipDispute(device_id=token.device_id,reporter_id=user.id,reason=encrypt_device_metadata("Verified retailer escalated a status concern; manual review required."),state="open")
            db.add(dispute);await db.flush();result["referral_id"]=dispute.id
    db.add(ApiAuditLog(request_id=request.state.request_id,action="retailer.device_check",actor_id=user.id))
    return result

@app.get("/api/v1/admin/ownership-disputes")
async def list_admin_disputes(request:Request,actor=Depends(require_role("admin")),db:AsyncSession=Depends(db_session)):
    user,roles=actor;require_fresh_mfa(request)
    await rate_limit(request,"admin_ownership_disputes",account=str(user.id),limit=60,window=3600)
    rows=(await db.scalars(select(OwnershipDispute).where(OwnershipDispute.state=="open").order_by(OwnershipDispute.created_at).limit(100))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="admin.ownership_disputes_read",actor_id=user.id))
    return [{"dispute_id":row.id,"device_id":row.device_id,"state":row.state,"created_at":row.created_at,"reason":decrypt_device_metadata(row.reason)} for row in rows]

@app.post("/api/v1/admin/ownership-disputes/{dispute_id}/resolve")
async def resolve_admin_dispute(dispute_id:UUID,body:DisputeResolution,request:Request,actor=Depends(require_role("admin")),db:AsyncSession=Depends(db_session)):
    user,roles=actor;require_fresh_mfa(request)
    await rate_limit(request,"admin_ownership_disputes",account=str(user.id),limit=30,window=3600)
    row=await db.scalar(select(OwnershipDispute).where(OwnershipDispute.id==dispute_id,OwnershipDispute.state=="open").with_for_update())
    if not row: raise HTTPException(404,"Open dispute not found")
    row.state="resolved";row.resolution=encrypt_device_metadata(body.resolution);row.resolved_by=user.id
    db.add(ApiAuditLog(request_id=request.state.request_id,action="admin.ownership_dispute_resolved",actor_id=user.id))
    return {"dispute_id":row.id,"state":row.state}
