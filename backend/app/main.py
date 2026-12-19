from contextlib import asynccontextmanager
import asyncio
import base64
import binascii
import json
import secrets
from uuid import UUID,uuid4
from fastapi import FastAPI,Depends,Header,HTTPException,Request,Response,Query,WebSocket,WebSocketDisconnect
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession
import structlog,hmac
from .config import settings
from .admin_overview import is_administrator, mount_admin_overview
from .db import SessionLocal,engine
from .logging_config import configure_logging
from .schemas import OtpStart,OtpVerify,RecoveryVerify,DeviceCreate,ConsentInput,PermissionStateInput,UserOutput,DeviceOutput,EmailRegister,ProfileComplete,PasswordLogin,EnrollmentProof,ManualImeiInput,LocationReport,LocationSocketTicketInput,SafeZoneCreate,SafeZoneUpdate,RecoveryCaseCreate,TotpCode,OwnershipTransferCreate,OwnershipTransferAccept,OwnershipTransferComplete,RetailerAccountCreate,RetailerVerificationRequest,RetailerDeviceCheck,DisputeResolution,RecoveryCaseUpdate,OwnershipEvidenceCreate,OwnershipEvidenceReview,TrustedContactInvite,EmergencyRescueCreate,ProtectionPreferenceUpdate,RemoteCommandInput,RemoteCommandAcknowledgement,InstallationSignature,PushRegistrationInput,RecoveryAssistantInput
from .services import IdentityService,DeviceService,digest,access_token,keyed_hash,decrypt_device_metadata,encrypt_device_metadata
from .models import UserSession,User,UserCredential,UserRole,Device,DeviceOwnership,ApiAuditLog,SecurityEvent,OwnershipDispute,HardwareIdentifier,Location,LocationEvent,DeviceTelemetry,DeviceInstallation,DevicePermission,DeviceKey,ConsentRecord,DevicePassport,LostDeviceCase,RecoveryEvent,MfaFactor,OwnershipTransfer,RetailerVerificationToken,RetailerAccount,OwnershipEvidence,TrustedContactGrant,EmergencyRescueShare,ProtectionPreference,RecoveryCode,Notification,SafeZone,GeofenceAlert,SecurityNonce,PushRegistration,RemoteCommand,RemoteCommandEvent
from .security import principal,rate_limit,client_ip,require_role
from sqlalchemy import select,update,delete,text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from pydantic import BaseModel,Field
from datetime import datetime,timezone,timedelta
from sqlalchemy import and_, cast, desc, func, or_
from geoalchemy2 import Geometry,WKTElement
from .location_security import location_signature_payload
from .geofencing import evaluate_location_for_zones
from .remote_command_security import canonical_installation_proof,verify_p256_signature,request_fingerprint,command_is_expired,can_transition,ANDROID_ACTIONS
from .push_delivery import send_wake,configured as push_provider_configured
from .sms_delivery import send_otp as send_sms_otp,configured as sms_delivery_configured,development_delivery_enabled,SmsNotConfigured,SmsDeliveryFailed
from .recovery_assistant import classify_intent,create_response

configure_logging()
log=structlog.get_logger()
redis=Redis.from_url(settings.redis_url,decode_responses=True)
EXPECTED_SCHEMA_REVISION="0013_append_only_audit"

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

async def remote_command_worker():
    """Expire queued commands and dispatch opaque push wake-ups with retries."""
    while True:
        await asyncio.sleep(5)
        now=datetime.now(timezone.utc)
        jobs=[]
        try:
            async with SessionLocal() as db:
                async with db.begin():
                    expired=(await db.scalars(select(RemoteCommand).where(RemoteCommand.status.in_(("pending","delivered")),RemoteCommand.expires_at<=now).order_by(RemoteCommand.expires_at).with_for_update(skip_locked=True).limit(200))).all()
                    for command in expired:
                        if can_transition(command.status,"expired"):
                            command.status="expired";command.completed_at=now
                            db.add(RemoteCommandEvent(command_id=command.id,status="expired",actor="system"))
                    await db.execute(delete(RemoteCommand).where(RemoteCommand.status.in_(("executed","failed","expired")),RemoteCommand.completed_at<now-timedelta(days=settings.remote_command_retention_days)))
                    due=(await db.execute(select(RemoteCommand,PushRegistration)
                        .join(PushRegistration,and_(PushRegistration.installation_id==RemoteCommand.installation_id,PushRegistration.ownership_epoch==RemoteCommand.ownership_epoch,PushRegistration.status=="active"))
                        .join(DeviceInstallation,and_(DeviceInstallation.id==RemoteCommand.installation_id,DeviceInstallation.device_id==RemoteCommand.device_id,DeviceInstallation.status=="active"))
                        .join(DeviceOwnership,and_(DeviceOwnership.id==DeviceInstallation.ownership_id,DeviceOwnership.device_id==RemoteCommand.device_id,DeviceOwnership.user_id==RemoteCommand.owner_id,DeviceOwnership.epoch==RemoteCommand.ownership_epoch,DeviceOwnership.ended_at.is_(None)))
                        .join(DeviceKey,and_(DeviceKey.installation_id==DeviceInstallation.id,DeviceKey.status=="active"))
                        .where(RemoteCommand.status=="pending",RemoteCommand.expires_at>now,RemoteCommand.push_state.in_(("pending","retry")),or_(RemoteCommand.push_next_attempt_at.is_(None),RemoteCommand.push_next_attempt_at<=now),RemoteCommand.push_attempts<5)
                        .order_by(RemoteCommand.created_at).with_for_update(skip_locked=True).limit(25))).all()
                    for command,registration in due:
                        command.push_attempts+=1
                        command.push_state="pending"
                        delay=min(300,15*(2**max(0,command.push_attempts-1)))
                        command.push_next_attempt_at=now+timedelta(seconds=delay)
                        jobs.append((command.id,registration.id,registration.provider,decrypt_device_metadata(registration.token_encrypted),command.installation_id,max(1,int((command.expires_at-now).total_seconds()))))
            for command_id,registration_id,provider,token,installation_id,ttl in jobs:
                result=await send_wake(provider,token,command_id,installation_id,ttl)
                async with SessionLocal() as db:
                    async with db.begin():
                        command=await db.scalar(select(RemoteCommand).where(RemoteCommand.id==command_id).with_for_update())
                        registration=await db.scalar(select(PushRegistration).where(PushRegistration.id==registration_id).with_for_update())
                        if not command or command.status!="pending": continue
                        if result.revoke_token and registration: registration.status="revoked"
                        if result.state=="accepted": command.push_state="accepted"
                        elif result.state=="not_configured": command.push_state="not_configured"
                        elif command.push_attempts>=5: command.push_state="disabled"
                        else: command.push_state="retry"
            if jobs and not settings.fcm_project_id and not settings.apns_team_id:
                log.warning("remote_command_push_not_configured",count=len(jobs))
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("remote_command_worker_failed")

@asynccontextmanager
async def lifespan(app:FastAPI):
    cleanup=asyncio.create_task(rescue_retention_loop())
    commands=asyncio.create_task(remote_command_worker())
    try: yield
    finally:
        cleanup.cancel()
        commands.cancel()
        try: await cleanup
        except asyncio.CancelledError: pass
        try: await commands
        except asyncio.CancelledError: pass
        await redis.aclose();await engine.dispose()

app=FastAPI(title="TraceBack AI API",version="0.4.0",description="Owner-authorized device identity, recovery and protection API. Platform reporting and emergency delivery remain best-effort and integration-dependent.",lifespan=lifespan)
async def db_session(request:Request):
    async with SessionLocal() as db:
        async with db.begin(): yield db
    # Publish only after the location transaction committed. Redis is a hint
    # channel; if it is unavailable the durable report remains readable by poll.
    event=getattr(request.state,"location_realtime_event",None)
    if event:
        try: await redis.publish(f"location:{event['device_id']}",json.dumps(event,separators=(",",":")))
        except Exception: log.exception("location_realtime_publish_failed",device_id=event["device_id"])
async def current_user(actor=Depends(principal)): return actor[0]

async def require_verified_phone(user:User,db:AsyncSession):
    verified=await db.scalar(select(UserCredential.id).where(UserCredential.user_id==user.id,UserCredential.kind=="phone",UserCredential.verified_at.is_not(None)))
    if not verified: raise HTTPException(403,"Verified mobile number required")

def require_fresh_mfa(request:Request):
    session=getattr(request.state,"session",None)
    verified_at=getattr(session,"mfa_verified_at",None) if session else None
    if not verified_at or (datetime.now(timezone.utc)-verified_at).total_seconds()>300:
        raise HTTPException(403,"Fresh MFA verification required")

mount_admin_overview(app, require_fresh_mfa)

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
    try:
        await db.execute(select(1))
        revision=await db.scalar(text("SELECT version_num FROM alembic_version"))
        if revision!=EXPECTED_SCHEMA_REVISION:
            raise HTTPException(503,detail={"status":"not_ready","reason":"database_migration_mismatch"})
        await redis.ping()
    except HTTPException:
        raise
    except Exception:
        log.exception("readiness_dependency_failed")
        raise HTTPException(503,detail={"status":"not_ready","reason":"dependency_unavailable"})
    return {"status":"ready"}

@app.post("/api/v1/auth/otp/challenges",status_code=202)
async def start_otp(body:OtpStart,request:Request,db:AsyncSession=Depends(db_session)):
    await rate_limit(request, "otp_resend",account=body.phone,limit=60,window=60,account_limit=1)
    await rate_limit(request, "otp_send",account=body.phone,limit=20,window=3600,account_limit=5)
    if settings.environment!="development" and not sms_delivery_configured():
        raise HTTPException(503,"Phone verification delivery is not configured for this environment")
    challenge,code=await IdentityService(db).start_otp(body.phone)
    result={"challenge_id":challenge,"expires_in":settings.otp_ttl_seconds}
    if development_delivery_enabled():
        result["development_code"]=code
    else:
        try:
            await send_sms_otp(body.phone,code)
        except SmsNotConfigured:
            raise HTTPException(503,"Phone verification delivery is not configured for this environment")
        except SmsDeliveryFailed:
            log.warning("otp_delivery_failed",request_id=request.state.request_id)
            raise HTTPException(503,"Phone verification message could not be delivered")
    return result

@app.post("/api/v1/auth/phone-link/challenges",status_code=202)
async def start_phone_link(body:OtpStart,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await require_owner_step_up(request,user,db)
    if settings.environment!="development" and not sms_delivery_configured():
        raise HTTPException(503,"Phone verification delivery is unavailable")
    await rate_limit(request,"phone_link_send",account=str(user.id),limit=5,window=3600)
    await rate_limit(request,"phone_link_send_phone",account=body.phone,limit=5,window=3600)
    count=await redis.incr(f"otp:{digest(body.phone)}")
    if count==1: await redis.expire(f"otp:{digest(body.phone)}",3600)
    if count>5: raise HTTPException(429,"Try again later")
    challenge,code=await IdentityService(db).start_otp(body.phone)
    await redis.setex(f"phone-link:{challenge}",settings.otp_ttl_seconds,str(user.id))
    result={"challenge_id":challenge,"expires_in":settings.otp_ttl_seconds}
    if development_delivery_enabled():
        result["development_code"]=code
    else:
        try:
            await send_sms_otp(body.phone,code)
        except (SmsNotConfigured,SmsDeliveryFailed):
            await redis.delete(f"phone-link:{challenge}")
            log.warning("phone_link_otp_delivery_failed",request_id=request.state.request_id)
            raise HTTPException(503,"Phone verification delivery is unavailable")
    return result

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
    await rate_limit(request,"otp_verify",account=str(body.challenge_id),limit=20,window=300,account_limit=5)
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
    status["is_admin"]=await is_administrator(db,user.id)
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
    result=await DeviceService(db).prove_installation(user.id,body.challenge_id,body.signature)
    device_id=result["traceback_device_id"];installation_id=result["installation_id"]
    old_commands=(await db.scalars(select(RemoteCommand).where(RemoteCommand.device_id==device_id,RemoteCommand.installation_id!=installation_id,RemoteCommand.status.in_(("pending","delivered"))).with_for_update())).all()
    for command in old_commands: _command_event(db,command,"failed","system","installation_rotated")
    await db.execute(update(PushRegistration).where(PushRegistration.device_id==device_id,PushRegistration.installation_id!=installation_id,PushRegistration.status=="active").values(status="revoked"))
    return result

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
async def set_consent(installation_id:UUID,body:ConsentInput,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    result=await DeviceService(db).consent(user.id,installation_id,body.purpose,body.granted,request.state.request_id)
    if body.purpose=="location" and not body.granted:
        pending=(await db.scalars(select(RemoteCommand).where(RemoteCommand.installation_id==installation_id,RemoteCommand.action=="request_location",RemoteCommand.status.in_(("pending","delivered"))).with_for_update())).all()
        for command in pending: _command_event(db,command,"failed","system","consent_revoked")
    return result

@app.post("/api/v1/installations/{installation_id}/permissions")
async def report_installation_permission(installation_id:UUID,body:PermissionStateInput,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    """Record the active Android location permission state for this installation."""
    return await DeviceService(db).report_permission_state(user.id,installation_id,body.purpose,body.granted,request.state.request_id)

@app.post("/api/v1/devices/{device_id}/locations",status_code=201)
async def report_location(device_id:UUID,body:LocationReport,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"device_location",account=str(user.id),device=str(device_id),limit=120,window=3600)
    # Serialize against account-wide consent withdrawal before accepting a report.
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    now=datetime.now(timezone.utc)
    observed=body.observed_at if body.observed_at.tzinfo else body.observed_at.replace(tzinfo=timezone.utc)
    if observed>now+timedelta(minutes=5) or observed<now-timedelta(hours=24): raise HTTPException(422,"Location observation time is outside the accepted window")
    row=(await db.execute(select(Device,DeviceOwnership,DeviceInstallation,DeviceKey).join(DeviceOwnership,DeviceOwnership.device_id==Device.id).join(DeviceInstallation,DeviceInstallation.device_id==Device.id).join(DeviceKey,DeviceKey.installation_id==DeviceInstallation.id).where(Device.id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None),DeviceInstallation.id==body.installation_id,DeviceInstallation.ownership_id==DeviceOwnership.id,DeviceInstallation.status=="active",DeviceKey.status=="active",DeviceOwnership.epoch==body.ownership_epoch).with_for_update(of=DeviceOwnership))).first()
    if not row: raise HTTPException(404,"Resource not found")
    device,ownership,installation,key=row
    permission=await db.scalar(select(DevicePermission.id).where(DevicePermission.installation_id==installation.id,DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None)).order_by(desc(DevicePermission.granted_at)))
    consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)).order_by(desc(ConsentRecord.granted_at)))
    if not consent:
        raise HTTPException(403,detail={"code":"location_consent_required","message":"Location consent is required."},headers={"Cache-Control":"no-store"})
    if not permission:
        raise HTTPException(403,detail={"code":"location_permission_required","message":"Location permission for this installation is required."},headers={"Cache-Control":"no-store"})
    import base64
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes
    try:
        public=base64.b64decode(key.public_key,validate=True)
        public_key=ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),public)
        public_key.verify(base64.b64decode(body.signature,validate=True),location_signature_payload(body),ec.ECDSA(hashes.SHA256()))
    except Exception: raise HTTPException(401,"Installation signature is invalid")
    event_id=body.event_id or UUID(bytes=__import__("hashlib").sha256((str(installation.id)+":"+body.signature).encode()).digest()[:16],version=4)
    inserted=await db.execute(pg_insert(Location).values(device_id=device.id,installation_id=installation.id,ownership_epoch=ownership.epoch,client_event_id=event_id,point=WKTElement(f"POINT({body.longitude} {body.latitude})",srid=4326),observed_at=observed,accuracy_m=body.accuracy_m,source="fused").on_conflict_do_nothing(index_elements=[Location.installation_id,Location.client_event_id]).returning(Location.id))
    location_id=inserted.scalar_one_or_none()
    if location_id is None:
        geometry=cast(Location.point,Geometry(srid=4326))
        prior=(await db.execute(select(Location.id,Location.observed_at,Location.accuracy_m,func.ST_Y(geometry),func.ST_X(geometry)).where(Location.installation_id==installation.id,Location.client_event_id==event_id))).first()
        same=bool(prior and prior.observed_at==observed and prior.accuracy_m==body.accuracy_m and abs(prior[3]-body.latitude)<1e-7 and abs(prior[4]-body.longitude)<1e-7)
        if not same: raise HTTPException(409,detail={"code":"location_event_id_conflict","message":"This report ID was already used for different location data."})
        return {"status":"accepted","duplicate":True,"event_id":event_id,"observed_at":observed,"retention_days":settings.location_history_days}
    db.add(DeviceTelemetry(device_id=device.id,installation_id=installation.id,ownership_epoch=ownership.epoch,battery_percent=body.battery_percent,charging=body.charging,network_type=body.network_type,observed_at=observed))
    db.add(LocationEvent(device_id=device.id,event_type="location_received"))
    # A fresh signed report from the target installation is an authenticated
    # execution acknowledgement for any still-valid location request already
    # delivered to that same ownership epoch.
    refresh_commands=(await db.scalars(select(RemoteCommand).where(RemoteCommand.device_id==device.id,RemoteCommand.owner_id==user.id,RemoteCommand.installation_id==installation.id,RemoteCommand.ownership_epoch==ownership.epoch,RemoteCommand.action=="request_location",RemoteCommand.status=="delivered",RemoteCommand.delivered_at<=observed,observed<=now,RemoteCommand.expires_at>now).with_for_update())).all()
    completed_command_ids=[]
    for command in refresh_commands:
        _command_event(db,command,"executed","device")
        completed_command_ids.append(str(command.id))
        db.add(ApiAuditLog(request_id=request.state.request_id,action="remote_command.request_location.executed",actor_id=user.id))
    await evaluate_location_for_zones(db,location_id=location_id,device_id=device.id,owner_id=user.id,ownership_epoch=ownership.epoch,observed_at=observed,accuracy_m=body.accuracy_m,request_id=request.state.request_id,now=now)
    await db.execute(__import__("sqlalchemy").delete(Location).where(Location.device_id==device.id,Location.observed_at<now-timedelta(days=settings.location_history_days)))
    await db.execute(__import__("sqlalchemy").delete(DeviceTelemetry).where(DeviceTelemetry.device_id==device.id,DeviceTelemetry.observed_at<now-timedelta(days=settings.location_history_days)))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="location.reading_ingested",actor_id=user.id))
    await db.flush()
    request.state.location_realtime_event={"type":"location.available","device_id":str(device.id),"ownership_epoch":ownership.epoch,"installation_id":str(installation.id),"location_id":str(location_id),"observed_at":observed.isoformat()}
    return {"status":"accepted","duplicate":False,"event_id":event_id,"observed_at":observed,"received_at":now,"retention_days":settings.location_history_days,"acknowledged_command_ids":completed_command_ids}

@app.post("/api/v1/realtime/location-ticket",status_code=201)
async def create_location_socket_ticket(body:LocationSocketTicketInput,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    """Mint a one-use, device-scoped ticket; bearer tokens never go in URLs."""
    await rate_limit(request,"realtime_ticket",account=str(user.id),device=str(body.device_id),limit=30,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==body.device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))
    if not owner: raise HTTPException(404,"Resource not found")
    consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)))
    allowed=select(DeviceInstallation.id).join(DevicePermission,DevicePermission.installation_id==DeviceInstallation.id).join(DeviceKey,DeviceKey.installation_id==DeviceInstallation.id).where(DeviceInstallation.device_id==body.device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DeviceKey.status=="active",DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None))
    if not consent: raise HTTPException(403,detail={"code":"location_consent_required","message":"Location consent is required for live updates."})
    if not await db.scalar(allowed.limit(1)): raise HTTPException(403,detail={"code":"location_permission_required","message":"An active installation location permission is required."})
    now=datetime.now(timezone.utc).timestamp()
    access_exp=float(getattr(request.state,"access_token_expires_at",0))
    ttl=min(30,int(access_exp-now))
    if ttl<1: raise HTTPException(401,"Session access token expired")
    ticket=secrets.token_urlsafe(32)
    ticket_data={"user_id":str(user.id),"session_id":str(request.state.session.id),"device_id":str(body.device_id),"ownership_epoch":owner.epoch,"access_expires_at":access_exp,"issued_at":now}
    await redis.set(f"ws-ticket:{digest(ticket)}",json.dumps(ticket_data,separators=(",",":")),ex=ttl,nx=True)
    db.add(ApiAuditLog(request_id=request.state.request_id,action="location.realtime_ticket_created",actor_id=user.id))
    return {"ticket":ticket,"expires_in":ttl,"device_id":str(body.device_id)}

async def realtime_authorized(ticket_data:dict,event:dict|None=None)->bool:
    now=datetime.now(timezone.utc)
    if now.timestamp()>=float(ticket_data.get("access_expires_at",0)): return False
    user_id=UUID(ticket_data["user_id"]); session_id=UUID(ticket_data["session_id"]); device_id=UUID(ticket_data["device_id"]); epoch=int(ticket_data["ownership_epoch"])
    async with SessionLocal() as db:
        session=await db.scalar(select(UserSession.id).join(User,User.id==UserSession.user_id).where(UserSession.id==session_id,UserSession.user_id==user_id,UserSession.revoked_at.is_(None),UserSession.expires_at>now,User.status=="active"))
        if not session: return False
        owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user_id,DeviceOwnership.ended_at.is_(None),DeviceOwnership.epoch==epoch))
        if not owner: return False
        consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user_id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)))
        if not consent: return False
        permitted=select(DeviceInstallation.id).join(DevicePermission,DevicePermission.installation_id==DeviceInstallation.id).join(DeviceKey,DeviceKey.installation_id==DeviceInstallation.id).where(DeviceInstallation.device_id==device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DeviceKey.status=="active",DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None))
        if event is None: return bool(await db.scalar(permitted.limit(1)))
        try:
            if event.get("type")!="location.available" or event.get("device_id")!=str(device_id) or int(event.get("ownership_epoch"))!=epoch: return False
            location_id=UUID(event["location_id"]); installation_id=UUID(event["installation_id"])
        except (KeyError,ValueError,TypeError): return False
        cutoff=now-timedelta(days=min(settings.location_history_days,7))
        return bool(await db.scalar(select(Location.id).where(Location.id==location_id,Location.device_id==device_id,Location.installation_id==installation_id,Location.ownership_epoch==epoch,Location.observed_at>=cutoff,Location.installation_id.in_(permitted))))

@app.websocket("/api/v1/realtime/locations")
async def location_updates_socket(websocket:WebSocket):
    allowed_origins={value.strip().rstrip("/") for value in settings.websocket_allowed_origins.split(",") if value.strip()}
    origin=(websocket.headers.get("origin") or "").rstrip("/")
    if not origin or origin not in allowed_origins:
        await websocket.close(code=4403,reason="Origin is not allowed")
        return
    await websocket.accept()
    try:
        raw=await asyncio.wait_for(websocket.receive_text(),timeout=5)
        if len(raw)>1024:
            await websocket.close(code=4401,reason="Authentication frame is too large"); return
        message=json.loads(raw)
        if not isinstance(message,dict) or message.get("type")!="authenticate" or not isinstance(message.get("ticket"),str) or len(message["ticket"])>128:
            await websocket.close(code=4401,reason="A valid one-use ticket is required"); return
        encoded=await redis.getdel(f"ws-ticket:{digest(message['ticket'])}")
        if not encoded:
            await websocket.close(code=4401,reason="Ticket is invalid, expired or already used"); return
        ticket_data=json.loads(encoded)
        if not await realtime_authorized(ticket_data):
            await websocket.close(code=4403,reason="Owner authorization or consent is no longer valid"); return
        channel=f"location:{ticket_data['device_id']}"
        pubsub=redis.pubsub()
        await pubsub.subscribe(channel)
        try:
            await websocket.send_json({"type":"ready","device_id":ticket_data["device_id"],"server_time":datetime.now(timezone.utc).isoformat()})
            checked_at=asyncio.get_running_loop().time(); heartbeat_at=checked_at
            while True:
                now_loop=asyncio.get_running_loop().time()
                if now_loop-checked_at>=10:
                    if not await realtime_authorized(ticket_data):
                        await websocket.close(code=4403,reason="Session, ownership or location consent changed"); return
                    checked_at=now_loop
                if now_loop-heartbeat_at>=25:
                    await websocket.send_json({"type":"heartbeat","server_time":datetime.now(timezone.utc).isoformat()})
                    heartbeat_at=now_loop
                item=await pubsub.get_message(ignore_subscribe_messages=True,timeout=1.0)
                if item and item.get("data"):
                    try: event=json.loads(item["data"])
                    except (TypeError,json.JSONDecodeError): continue
                    if not await realtime_authorized(ticket_data):
                        await websocket.close(code=4403,reason="Session, ownership or location consent changed"); return
                    if not await realtime_authorized(ticket_data,event):
                        # A stale event can be dropped without exposing it; the
                        # periodic check closes the socket if authorization changed.
                        continue
                    await websocket.send_json({"type":"location.available","device_id":ticket_data["device_id"],"observed_at":event.get("observed_at")})
                    checked_at=asyncio.get_running_loop().time()
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()
    except WebSocketDisconnect:
        return
    except asyncio.TimeoutError:
        await websocket.close(code=4401,reason="Authentication timed out")
    except Exception:
        log.exception("location_websocket_failed")
        try: await websocket.close(code=1013,reason="Realtime service unavailable; use polling")
        except Exception: pass

def encode_location_cursor(observed_at: datetime, location_id: UUID) -> str:
    value=f"{observed_at.isoformat()}|{location_id}"
    return base64.urlsafe_b64encode(value.encode()).decode().rstrip("=")

def decode_location_cursor(value: str) -> tuple[datetime, UUID]:
    try:
        padded=value+"="*((4-len(value)%4)%4)
        observed_text,location_text=base64.urlsafe_b64decode(padded.encode()).decode().split("|",1)
        observed=datetime.fromisoformat(observed_text)
        if observed.tzinfo is None: raise ValueError("timezone required")
        return observed,UUID(location_text)
    except (ValueError,UnicodeDecodeError,binascii.Error):
        raise HTTPException(422,"History cursor is invalid")

class LocationRetentionInput(BaseModel):
    retention_days: int = Field(ge=1, le=7)

@app.get("/api/v1/devices/{device_id}/locations")
async def get_locations(device_id:UUID,request:Request,response:Response,user:User=Depends(current_user),db:AsyncSession=Depends(db_session),limit:int=Query(default=50,ge=1,le=200),start_at:datetime|None=None,end_at:datetime|None=None,cursor:str|None=Query(default=None,max_length=256)):
    await rate_limit(request,"device_location_read",account=str(user.id),device=str(device_id),limit=300,window=3600)
    response.headers["Cache-Control"]="no-store"
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)))
    if not consent:
        raise HTTPException(403,detail={"code":"location_consent_required","message":"Location consent was revoked or has not been granted."},headers={"Cache-Control":"no-store"})
    permitted_installations=select(DeviceInstallation.id).join(DevicePermission,DevicePermission.installation_id==DeviceInstallation.id).where(DeviceInstallation.device_id==device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None))
    if not await db.scalar(permitted_installations.limit(1)):
        raise HTTPException(403,detail={"code":"location_permission_required","message":"Location permission was revoked or has not been granted for this installation."},headers={"Cache-Control":"no-store"})
    now=datetime.now(timezone.utc)
    retention_days=min(max(int(user.location_history_retention_days or 7),1),settings.location_history_days)
    cutoff=now-timedelta(days=retention_days)
    if start_at is not None and (start_at.tzinfo is None or start_at < cutoff or start_at > now):
        raise HTTPException(422,"start_at must be timezone-aware and within the retained history window")
    if end_at is not None and end_at.tzinfo is None:
        raise HTTPException(422,"end_at must be timezone-aware")
    if start_at is not None and end_at is not None and start_at >= end_at:
        raise HTTPException(422,"start_at must be earlier than end_at")
    if end_at is not None and end_at > now:
        raise HTTPException(422,"end_at cannot be in the future")
    point_geometry=cast(Location.point,Geometry(srid=4326))
    history_query=select(Location,func.ST_Y(point_geometry).label("latitude"),func.ST_X(point_geometry).label("longitude")).where(Location.device_id==device_id,Location.ownership_epoch==owner.epoch,Location.installation_id.in_(permitted_installations),Location.observed_at>=cutoff)
    if start_at is not None: history_query=history_query.where(Location.observed_at>=start_at)
    if end_at is not None: history_query=history_query.where(Location.observed_at<=end_at)
    if cursor:
        cursor_time,cursor_id=decode_location_cursor(cursor)
        history_query=history_query.where(or_(Location.observed_at<cursor_time,and_(Location.observed_at==cursor_time,Location.id<cursor_id)))
    rows=(await db.execute(history_query.order_by(desc(Location.observed_at),desc(Location.id)).limit(limit+1))).all()
    has_more=len(rows)>limit
    rows=rows[:limit]
    db.add(ApiAuditLog(request_id=request.state.request_id,action="location.history_read",actor_id=user.id))
    telemetry=(await db.execute(select(DeviceTelemetry).where(DeviceTelemetry.device_id==device_id,DeviceTelemetry.ownership_epoch==owner.epoch,DeviceTelemetry.installation_id.in_(permitted_installations),DeviceTelemetry.observed_at>=cutoff).order_by(desc(DeviceTelemetry.observed_at),desc(DeviceTelemetry.received_at)).limit(1))).scalar_one_or_none()
    is_fresh=lambda observed: 0 <= (now-observed).total_seconds() <= settings.location_stale_after_seconds
    # A fresh server receipt proves the enrolled phone contacted this service
    # recently; it is not a live network probe. Stale receipt means no recent
    # location sync/heartbeat is available, not proof the phone is powered off.
    connection_status="unknown" if telemetry is None else "online" if is_fresh(telemetry.received_at) else "stale"
    return {"items":[{"id":str(loc.id),"latitude":lat,"longitude":lon,"accuracy_m":loc.accuracy_m,"observed_at":loc.observed_at,"received_at":loc.received_at,"source":loc.source,"fresh":is_fresh(loc.observed_at)} for loc,lat,lon in rows],"next_cursor":encode_location_cursor(rows[-1][0].observed_at,rows[-1][0].id) if has_more and rows else None,"latest_telemetry":None if not telemetry else {"battery_percent":telemetry.battery_percent,"charging":telemetry.charging,"network_type":telemetry.network_type,"observed_at":telemetry.observed_at,"received_at":telemetry.received_at,"fresh":is_fresh(telemetry.observed_at)},"connection_status":connection_status,"last_contact_at":telemetry.received_at if telemetry else None,"server_time":now,"stale_after_seconds":settings.location_stale_after_seconds,"retention_days":retention_days,"max_retention_days":min(settings.location_history_days,7),"history_window_start":cutoff}

@app.get("/api/v1/devices/{device_id}/locations/{location_id}/address")
async def get_saved_location_address(device_id:UUID,location_id:UUID,request:Request,response:Response,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    """Resolve an owner-selected, retained report; never accept arbitrary coordinates."""
    response.headers["Cache-Control"]="no-store"
    await rate_limit(request,"saved_location_address",account=str(user.id),device=str(device_id),limit=10,window=3600)
    # Serialize against account-wide consent withdrawal, as location reads do.
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)))
    if not consent: raise HTTPException(403,detail={"code":"location_consent_required","message":"Location consent was revoked or has not been granted."})
    permitted=select(DeviceInstallation.id).join(DevicePermission,DevicePermission.installation_id==DeviceInstallation.id).where(DeviceInstallation.device_id==device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None))
    if not await db.scalar(permitted.limit(1)): raise HTTPException(403,detail={"code":"location_permission_required","message":"An active installation location permission is required."})
    cutoff=datetime.now(timezone.utc)-timedelta(days=min(max(int(user.location_history_retention_days or 7),1),settings.location_history_days))
    geometry=cast(Location.point,Geometry(srid=4326))
    saved=(await db.execute(select(Location,func.ST_Y(geometry).label("latitude"),func.ST_X(geometry).label("longitude")).where(Location.id==location_id,Location.device_id==device_id,Location.ownership_epoch==owner.epoch,Location.installation_id.in_(permitted),Location.observed_at>=cutoff))).first()
    if not saved: raise HTTPException(404,"Resource not found")
    loc,latitude,longitude=saved
    rounded=f"{latitude:.5f}:{longitude:.5f}"
    cache_key=f"location-address:{digest((settings.location_geocoder_url or 'disabled')+':'+rounded)}"
    cached=await redis.get(cache_key)
    if cached:
        db.add(ApiAuditLog(request_id=request.state.request_id,action="location.address_read",actor_id=user.id))
        return {"address":cached,"attribution":settings.location_geocoder_attribution,"provider":settings.location_geocoder_url,"approximate":True}
    if not settings.location_geocoder_url:
        raise HTTPException(503,detail={"code":"geocoder_unavailable","message":"Address lookup is not configured."})
    # Public Nominatim is a shared, low-capacity service. Serialize uncached
    # calls globally to stay at or below one request per second across workers.
    if not await redis.set("location-address:provider-throttle", "1", nx=True, ex=1):
        raise HTTPException(429,detail={"code":"geocoder_rate_limited","message":"Address lookup is busy. Try again in a moment."},headers={"Retry-After":"2"})
    try:
        import httpx
        async with httpx.AsyncClient(timeout=6,follow_redirects=False,trust_env=False,headers={"User-Agent":settings.location_geocoder_user_agent,"Accept":"application/json"}) as client:
            result=await client.get(settings.location_geocoder_url,params={"format":"jsonv2","lat":latitude,"lon":longitude,"zoom":18,"addressdetails":1})
        if result.status_code!=200 or len(result.content)>100_000:
            raise HTTPException(502,detail={"code":"geocoder_unavailable","message":"Address lookup is unavailable right now."})
        payload=result.json()
    except HTTPException:
        raise
    except Exception:
        log.warning("saved_location_geocode_failed",device_id=str(device_id))
        raise HTTPException(502,detail={"code":"geocoder_unavailable","message":"Address lookup is unavailable right now."})
    address=payload.get("display_name") if isinstance(payload,dict) else None
    if not isinstance(address,str) or not address.strip() or len(address)>1000:
        raise HTTPException(404,detail={"code":"address_not_found","message":"No nearby address was found for this report."})
    await redis.setex(cache_key,86400,address.strip())
    db.add(ApiAuditLog(request_id=request.state.request_id,action="location.address_read",actor_id=user.id))
    return {"address":address.strip(),"attribution":settings.location_geocoder_attribution,"provider":settings.location_geocoder_url,"approximate":True}

@app.put("/api/v1/devices/{device_id}/locations/retention")
async def set_location_retention(device_id:UUID,body:LocationRetentionInput,request:Request,response:Response,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    response.headers["Cache-Control"]="no-store"
    await rate_limit(request,"location_retention_update",account=str(user.id),device=str(device_id),limit=10,window=3600)
    locked_user=await db.scalar(select(User).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    if body.retention_days not in (1,3,7) or body.retention_days>settings.location_history_days: raise HTTPException(422,"Retention must be 1, 3 or 7 days and cannot exceed the configured maximum")
    locked_user.location_history_retention_days=body.retention_days
    cutoff=datetime.now(timezone.utc)-timedelta(days=body.retention_days)
    # An account-wide shorter preference takes effect immediately across its currently owned devices.
    device_ids=select(DeviceOwnership.device_id).where(DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None))
    await db.execute(delete(Location).where(Location.device_id.in_(device_ids),Location.observed_at<cutoff))
    await db.execute(delete(DeviceTelemetry).where(DeviceTelemetry.device_id.in_(device_ids),DeviceTelemetry.observed_at<cutoff))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="location.retention_updated",actor_id=user.id))
    return {"retention_days":body.retention_days,"max_retention_days":min(settings.location_history_days,7),"effective_at":datetime.now(timezone.utc)}

@app.delete("/api/v1/devices/{device_id}/locations")
async def delete_location_history(device_id:UUID,request:Request,response:Response,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    response.headers["Cache-Control"]="no-store"
    await rate_limit(request,"location_history_delete",account=str(user.id),device=str(device_id),limit=5,window=3600)
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    locations=await db.execute(delete(Location).where(Location.device_id==device_id,Location.ownership_epoch==owner.epoch))
    telemetry=await db.execute(delete(DeviceTelemetry).where(DeviceTelemetry.device_id==device_id,DeviceTelemetry.ownership_epoch==owner.epoch))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="location.history_deleted",actor_id=user.id))
    return {"deleted_locations":locations.rowcount or 0,"deleted_telemetry":telemetry.rowcount or 0}

@app.post("/api/v1/devices/{device_id}/recovery-assistant")
async def recovery_assistant(device_id:UUID,body:RecoveryAssistantInput,request:Request,response:Response,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    """Summarize only current-owner data; the model can classify intent, never answer from telemetry."""
    response.headers["Cache-Control"]="no-store"
    await rate_limit(request,"recovery_assistant",account=str(user.id),device=str(device_id),limit=30,window=3600)
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    device=await db.get(Device,device_id)
    passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==device_id))
    if not device: raise HTTPException(404,"Resource not found")

    consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)))
    permitted_installations=select(DeviceInstallation.id).join(DevicePermission,DevicePermission.installation_id==DeviceInstallation.id).where(DeviceInstallation.device_id==device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None))
    has_permission=bool(await db.scalar(permitted_installations.limit(1)))
    location_allowed=bool(consent and has_permission)
    if not consent:
        access_reason="Location consent is inactive. This response contains no location history."
    elif not has_permission:
        access_reason="No active enrolled installation has a recorded location permission grant. This response contains no location history; current OS permission state is not known."
    else:
        access_reason="Location data is available from current-owner server records. Current OS permission and phone connectivity may have changed since the last report."

    now=datetime.now(timezone.utc)
    retention_days=min(max(int(user.location_history_retention_days or 7),1),settings.location_history_days)
    cutoff=now-timedelta(days=retention_days)
    location_rows=[]
    telemetry=None
    recovery_case_states=(await db.scalars(select(LostDeviceCase.state)
        .where(LostDeviceCase.device_id==device_id,LostDeviceCase.owner_id==user.id)
        .order_by(desc(LostDeviceCase.id)).limit(20))).all()
    history_summary={"count":0,"oldest_observed_at":None,"newest_observed_at":None,"min_accuracy_m":None,"max_accuracy_m":None}
    if location_allowed:
        geometry=cast(Location.point,Geometry(srid=4326))
        history_filter=(Location.device_id==device_id,Location.ownership_epoch==owner.epoch,Location.installation_id.in_(permitted_installations),Location.observed_at>=cutoff)
        stats=await db.execute(select(func.count(Location.id),func.min(Location.observed_at),func.max(Location.observed_at),func.min(Location.accuracy_m),func.max(Location.accuracy_m)).where(*history_filter))
        count,oldest,newest,min_accuracy,max_accuracy=stats.one()
        history_summary={"count":int(count or 0),"oldest_observed_at":oldest.isoformat() if oldest else None,"newest_observed_at":newest.isoformat() if newest else None,"min_accuracy_m":float(min_accuracy) if min_accuracy is not None else None,"max_accuracy_m":float(max_accuracy) if max_accuracy is not None else None}
        rows=(await db.execute(select(Location,func.ST_Y(geometry).label("latitude"),func.ST_X(geometry).label("longitude"))
            .where(*history_filter)
            .order_by(desc(Location.observed_at),desc(Location.id)).limit(200))).all()
        for loc,latitude,longitude in rows:
            age=(now-loc.observed_at).total_seconds()
            location_rows.append({"latitude":float(latitude),"longitude":float(longitude),"accuracy_m":float(loc.accuracy_m),"observed_at":loc.observed_at.isoformat(),"received_at":loc.received_at.isoformat(),"source":loc.source,"fresh":0<=age<=settings.location_stale_after_seconds})
        telemetry_row=await db.scalar(select(DeviceTelemetry)
            .where(DeviceTelemetry.device_id==device_id,DeviceTelemetry.ownership_epoch==owner.epoch,DeviceTelemetry.installation_id.in_(permitted_installations),DeviceTelemetry.observed_at>=cutoff)
            .order_by(desc(DeviceTelemetry.observed_at),desc(DeviceTelemetry.received_at)).limit(1))
        if telemetry_row:
            telemetry={"battery_percent":telemetry_row.battery_percent,"charging":telemetry_row.charging,"network_type":telemetry_row.network_type,"observed_at":telemetry_row.observed_at.isoformat(),"received_at":telemetry_row.received_at.isoformat()}

    question=" ".join(body.question.split())
    intent,provider,provider_note=await classify_intent(question,body.use_local_ollama)
    context={
        "as_of":now.isoformat(),
        "device":{"id":str(device.id),"label":device.label,"platform":device.platform,"passport_status":passport.status if passport else "unknown"},
        "location_access":{"allowed":location_allowed,"reason":access_reason},
        "locations":location_rows,
        "history_summary":history_summary,
        "telemetry":telemetry,
        "recovery_cases":[{"state":state} for state in recovery_case_states],
    }
    db.add(ApiAuditLog(request_id=request.state.request_id,action="recovery_assistant.queried",actor_id=user.id))
    return create_response(question,intent,provider,provider_note,context,body.include_incident_report)

class LostModeInput(BaseModel):
    enabled: bool
    idempotency_key: UUID = Field(default_factory=uuid4)

async def _active_installation_key(db:AsyncSession,installation_id:UUID,ownership_epoch:int):
    ownership=await db.scalar(select(DeviceOwnership).join(DeviceInstallation,DeviceInstallation.ownership_id==DeviceOwnership.id).where(DeviceInstallation.id==installation_id,DeviceInstallation.status=="active",DeviceOwnership.ended_at.is_(None),DeviceOwnership.epoch==ownership_epoch).with_for_update())
    if not ownership: raise HTTPException(404,"Resource not found")
    installation=await db.scalar(select(DeviceInstallation).where(DeviceInstallation.id==installation_id,DeviceInstallation.device_id==ownership.device_id,DeviceInstallation.ownership_id==ownership.id,DeviceInstallation.status=="active").with_for_update())
    key=await db.scalar(select(DeviceKey).where(DeviceKey.installation_id==installation_id,DeviceKey.status=="active"))
    if not installation or not key: raise HTTPException(404,"Resource not found")
    device=await db.get(Device,ownership.device_id)
    return device,ownership,installation,key

async def _verify_installation_proof(db:AsyncSession,installation_id:UUID,proof:InstallationSignature,purpose:str,*fields:str):
    now=datetime.now(timezone.utc)
    if abs(int(now.timestamp())-proof.timestamp)>300: raise HTTPException(401,"Installation proof expired")
    device,owner,installation,key=await _active_installation_key(db,installation_id,proof.ownership_epoch)
    canonical=canonical_installation_proof(purpose,installation_id,proof.ownership_epoch,proof.timestamp,proof.nonce,*fields)
    if not verify_p256_signature(key.public_key,proof.signature,canonical): raise HTTPException(401,"Installation signature rejected")
    inserted=await db.execute(pg_insert(SecurityNonce).values(nonce=proof.nonce,expires_at=now+timedelta(minutes=10)).on_conflict_do_nothing(index_elements=[SecurityNonce.nonce]).returning(SecurityNonce.nonce))
    if inserted.scalar_one_or_none() is None: raise HTTPException(409,detail={"code":"replayed_installation_request","message":"This signed request was already used."})
    await db.execute(delete(SecurityNonce).where(SecurityNonce.expires_at<now-timedelta(minutes=5)))
    return device,owner,installation,key

def _command_event(db:AsyncSession,command:RemoteCommand,status:str,actor:str,failure_code:str|None=None):
    if not can_transition(command.status,status): raise HTTPException(409,"Invalid command status transition")
    command.status=status
    command.failure_code=failure_code
    if status=="delivered": command.delivered_at=datetime.now(timezone.utc)
    if status in {"executed","failed","expired"}: command.completed_at=datetime.now(timezone.utc)
    db.add(RemoteCommandEvent(command_id=command.id,status=status,actor=actor,failure_code=failure_code))

def _command_summary(command:RemoteCommand):
    return {"command_id":command.id,"device_id":command.device_id,"action":command.action,"status":command.status,"push_state":command.push_state,"failure_code":command.failure_code,"created_at":command.created_at,"expires_at":command.expires_at,"delivered_at":command.delivered_at,"completed_at":command.completed_at}

async def _expire_device_commands(db:AsyncSession,device_id:UUID,owner_id:UUID,now:datetime):
    due=(await db.scalars(select(RemoteCommand).where(RemoteCommand.device_id==device_id,RemoteCommand.owner_id==owner_id,RemoteCommand.status.in_(("pending","delivered")),RemoteCommand.expires_at<=now).with_for_update())).all()
    for command in due: _command_event(db,command,"expired","system")

async def _create_remote_command(device_id:UUID,body:RemoteCommandInput,request:Request,user:User,db:AsyncSession):
    await require_owner_step_up(request,user,db)
    await rate_limit(request,"remote_command",account=str(user.id),device=str(device_id),limit=10,window=60)
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    device=await db.get(Device,device_id)
    if not device: raise HTTPException(404,"Resource not found")
    # This API only accepts commands for the Android executor currently in the
    # repository. iOS command delivery stays disabled until its signed executor
    # and platform tests are implemented.
    if device.platform!="android": raise HTTPException(409,detail={"code":"platform_command_executor_unavailable","message":"Remote recovery commands are not available for this platform build."})
    installation=(await db.execute(select(DeviceInstallation,DeviceKey).join(DeviceKey,DeviceKey.installation_id==DeviceInstallation.id).where(DeviceInstallation.device_id==device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DeviceKey.status=="active").order_by(DeviceInstallation.created_at.desc()).with_for_update())).first()
    if not installation: raise HTTPException(409,detail={"code":"active_installation_required","message":"No verified active installation is available for this device."})
    install,key=installation
    if body.action in {"ring","stop_ringing"} and body.expires_in_seconds>60:
        raise HTTPException(422,detail={"code":"ring_ttl_too_long","message":"Ring commands can remain pending for at most 60 seconds."})
    if body.expires_in_seconds>settings.remote_command_max_ttl_seconds:
        raise HTTPException(422,detail={"code":"command_ttl_too_long","message":"Command expiry exceeds the configured maximum."})
    if body.action=="request_location":
        consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)))
        permission=await db.scalar(select(DevicePermission.id).where(DevicePermission.installation_id==install.id,DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None)))
        if not consent or not permission: raise HTTPException(403,detail={"code":"location_consent_required","message":"Current location consent and installation permission are required."})
    request_hash=request_fingerprint(device_id,install.id,owner.epoch,body.action,body.message)
    previous=await db.scalar(select(RemoteCommand).where(RemoteCommand.owner_id==user.id,RemoteCommand.idempotency_key==body.idempotency_key).with_for_update())
    if previous:
        if previous.request_hash!=request_hash: raise HTTPException(409,detail={"code":"idempotency_key_conflict","message":"This idempotency key was already used for a different command."})
        return _command_summary(previous)
    now=datetime.now(timezone.utc)
    active_push=await db.scalar(select(PushRegistration).where(PushRegistration.installation_id==install.id,PushRegistration.ownership_epoch==owner.epoch,PushRegistration.status=="active").order_by(PushRegistration.updated_at.desc()))
    push_state="pending" if active_push and push_provider_configured(active_push.provider) else "not_configured"
    command=RemoteCommand(owner_id=user.id,device_id=device_id,installation_id=install.id,ownership_epoch=owner.epoch,action=body.action,payload_encrypted=encrypt_device_metadata(json.dumps({"message":body.message} if body.message else {},separators=(",",":"))),request_hash=request_hash,idempotency_key=body.idempotency_key,status="pending",push_state=push_state,push_next_attempt_at=now if push_state=="pending" else None,created_at=now,expires_at=now+timedelta(seconds=body.expires_in_seconds))
    db.add(command);await db.flush()
    db.add(RemoteCommandEvent(command_id=command.id,status="pending",actor="owner"))
    db.add(ApiAuditLog(request_id=request.state.request_id,action=f"remote_command.{body.action}.requested",actor_id=user.id))
    return _command_summary(command)

@app.post("/api/v1/devices/{device_id}/remote-commands",status_code=202)
async def create_remote_command(device_id:UUID,body:RemoteCommandInput,request:Request,response:Response,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    response.headers["Cache-Control"]="no-store"
    return await _create_remote_command(device_id,body,request,user,db)

@app.get("/api/v1/devices/{device_id}/remote-commands")
async def remote_command_history(device_id:UUID,request:Request,response:Response,user:User=Depends(current_user),db:AsyncSession=Depends(db_session),limit:int=Query(50,ge=1,le=100)):
    response.headers["Cache-Control"]="no-store"
    await rate_limit(request,"remote_command_history",account=str(user.id),device=str(device_id),limit=120,window=3600)
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)))
    if not owner: raise HTTPException(404,"Resource not found")
    now=datetime.now(timezone.utc);await _expire_device_commands(db,device_id,user.id,now)
    rows=(await db.scalars(select(RemoteCommand).where(RemoteCommand.device_id==device_id,RemoteCommand.owner_id==user.id,RemoteCommand.ownership_epoch==owner.epoch).order_by(RemoteCommand.created_at.desc()).limit(limit))).all()
    ids=[row.id for row in rows]
    events=(await db.scalars(select(RemoteCommandEvent).where(RemoteCommandEvent.command_id.in_(ids)).order_by(RemoteCommandEvent.created_at))).all() if ids else []
    by_command={str(row.id):[] for row in rows}
    for event in events: by_command[str(event.command_id)].append({"status":event.status,"actor":event.actor,"failure_code":event.failure_code,"at":event.created_at})
    db.add(ApiAuditLog(request_id=request.state.request_id,action="remote_command.history_read",actor_id=user.id))
    return {"items":[{**_command_summary(row),"events":by_command[str(row.id)]} for row in rows]}

@app.post("/api/v1/installations/{installation_id}/commands/pull")
async def pull_remote_commands(installation_id:UUID,proof:InstallationSignature,request:Request,response:Response,db:AsyncSession=Depends(db_session)):
    response.headers["Cache-Control"]="no-store"
    await rate_limit(request,"remote_command_pull",account=str(installation_id),device=str(installation_id),limit=120,window=3600)
    device,owner,install,key=await _verify_installation_proof(db,installation_id,proof,"commands-pull")
    now=datetime.now(timezone.utc);await _expire_device_commands(db,device.id,owner.user_id,now)
    rows=(await db.scalars(select(RemoteCommand).where(RemoteCommand.installation_id==install.id,RemoteCommand.ownership_epoch==owner.epoch,RemoteCommand.status=="pending",RemoteCommand.expires_at>now).order_by(RemoteCommand.created_at).with_for_update(skip_locked=True).limit(20))).all()
    items=[]
    for command in rows:
        if command.action=="request_location":
            consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==owner.user_id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)))
            permission=await db.scalar(select(DevicePermission.id).where(DevicePermission.installation_id==install.id,DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None)))
            if not consent or not permission:
                _command_event(db,command,"failed","system","consent_revoked")
                continue
        _command_event(db,command,"delivered","device")
        payload=json.loads(decrypt_device_metadata(command.payload_encrypted))
        items.append({"command_id":command.id,"action":command.action,"message":payload.get("message"),"ownership_epoch":command.ownership_epoch,"expires_at":command.expires_at})
    db.add(ApiAuditLog(request_id=request.state.request_id,action="remote_command.installation_pull",actor_id=owner.user_id))
    return {"items":items,"server_time":now}

@app.post("/api/v1/installations/{installation_id}/push-registration")
async def register_push_token(installation_id:UUID,body:PushRegistrationInput,request:Request,response:Response,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    response.headers["Cache-Control"]="no-store"
    await rate_limit(request,"push_registration",account=str(user.id),device=str(installation_id),limit=10,window=3600)
    token_hash=keyed_hash("push-token",body.token)
    device,owner,install,key=await _verify_installation_proof(db,installation_id,body,"push-register",body.provider,token_hash)
    if owner.user_id!=user.id: raise HTTPException(404,"Resource not found")
    expected_provider="fcm" if device.platform=="android" else "apns" if device.platform=="ios" else "unsupported"
    if body.provider!=expected_provider: raise HTTPException(422,"Push provider does not match enrolled platform")
    if not await db.scalar(select(DevicePermission.id).where(DevicePermission.installation_id==install.id,DevicePermission.purpose=="notifications",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None))):
        raise HTTPException(403,detail={"code":"notification_consent_required","message":"Grant notification consent on this installation before registering push."})
    existing=await db.scalar(select(PushRegistration).where(PushRegistration.token_hash==token_hash).with_for_update())
    now=datetime.now(timezone.utc)
    if existing:
        existing.owner_id=user.id;existing.device_id=device.id;existing.installation_id=install.id;existing.ownership_epoch=owner.epoch;existing.provider=body.provider;existing.token_encrypted=encrypt_device_metadata(body.token);existing.status="active";existing.updated_at=now
        registration=existing
    else:
        registration=PushRegistration(owner_id=user.id,device_id=device.id,installation_id=install.id,ownership_epoch=owner.epoch,provider=body.provider,token_hash=token_hash,token_encrypted=encrypt_device_metadata(body.token),status="active")
        db.add(registration)
    if push_provider_configured(body.provider):
        await db.execute(update(RemoteCommand).where(RemoteCommand.installation_id==install.id,RemoteCommand.ownership_epoch==owner.epoch,RemoteCommand.status=="pending").values(push_state="pending",push_next_attempt_at=now))
    db.add(ApiAuditLog(request_id=request.state.request_id,action="push.registration_added",actor_id=user.id))
    return {"registered":True,"provider":body.provider}

@app.post("/api/v1/installations/{installation_id}/push-registration/revoke")
async def revoke_push_token(installation_id:UUID,proof:InstallationSignature,request:Request,response:Response,db:AsyncSession=Depends(db_session)):
    response.headers["Cache-Control"]="no-store"
    await rate_limit(request,"push_registration_revoke",account=str(installation_id),device=str(installation_id),limit=20,window=3600)
    device,owner,install,key=await _verify_installation_proof(db,installation_id,proof,"push-revoke")
    rows=(await db.scalars(select(PushRegistration).where(PushRegistration.installation_id==install.id,PushRegistration.ownership_epoch==owner.epoch,PushRegistration.status=="active").with_for_update())).all()
    for registration in rows: registration.status="revoked"
    db.add(ApiAuditLog(request_id=request.state.request_id,action="push.registration_revoked",actor_id=owner.user_id))
    return {"revoked":len(rows)}

@app.post("/api/v1/remote-commands/{command_id}/ack")
async def acknowledge_remote_command(command_id:UUID,body:RemoteCommandAcknowledgement,request:Request,response:Response,db:AsyncSession=Depends(db_session)):
    response.headers["Cache-Control"]="no-store"
    await rate_limit(request,"remote_command_ack",account=str(body.installation_id),device=str(command_id),limit=120,window=3600)
    code=body.failure_code or ""
    device,owner,install,key=await _verify_installation_proof(db,body.installation_id,body,"command-ack",str(command_id),body.status,code)
    command=await db.scalar(select(RemoteCommand).where(RemoteCommand.id==command_id,RemoteCommand.device_id==device.id,RemoteCommand.installation_id==install.id,RemoteCommand.ownership_epoch==owner.epoch,RemoteCommand.owner_id==owner.user_id).with_for_update())
    if not command: raise HTTPException(404,"Resource not found")
    now=datetime.now(timezone.utc)
    if command_is_expired(command.expires_at,now) and command.status in {"pending","delivered"}:
        _command_event(db,command,"expired","system")
        return JSONResponse(status_code=410,content={"command_id":str(command.id),"status":"expired"})
    if command.status in {"executed","failed"}:
        if command.status==body.status: return {"command_id":command.id,"status":command.status,"duplicate":True}
        raise HTTPException(409,"Command already has a terminal status")
    if command.status!="delivered": raise HTTPException(409,"Command must be delivered before it can be acknowledged")
    if body.status=="failed" and not body.failure_code: raise HTTPException(422,"A failure code is required for failed commands")
    if body.status=="executed":
        passport=await db.scalar(select(DevicePassport).where(DevicePassport.device_id==device.id).with_for_update())
        if command.action=="lost_mode_enable" and passport: passport.status="lost"
        elif command.action in {"lost_mode_disable","complete_recovery"}:
            active_cases=(await db.scalars(select(LostDeviceCase).where(LostDeviceCase.device_id==device.id,LostDeviceCase.owner_id==owner.user_id,LostDeviceCase.state=="open").with_for_update())).all()
            if command.action=="complete_recovery":
                for case in active_cases:
                    case.state="recovered";db.add(RecoveryEvent(case_id=case.id,kind="recovery_completed",details="Owner-initiated app command acknowledged by the enrolled installation."))
            if passport and (command.action=="complete_recovery" or not active_cases): passport.status="registered"
    _command_event(db,command,body.status,"device",body.failure_code)
    db.add(ApiAuditLog(request_id=request.state.request_id,action=f"remote_command.{command.action}.{body.status}",actor_id=owner.user_id))
    return {"command_id":command.id,"status":command.status,"completed_at":command.completed_at,"duplicate":False}

@app.put("/api/v1/devices/{device_id}/lost-mode",status_code=202)
async def set_lost_mode(device_id:UUID,body:LostModeInput,request:Request,response:Response,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    response.headers["Cache-Control"]="no-store"
    command=RemoteCommandInput(action="lost_mode_enable" if body.enabled else "lost_mode_disable",expires_in_seconds=300,idempotency_key=body.idempotency_key)
    return await _create_remote_command(device_id,command,request,user,db)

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
    queued_commands=(await db.scalars(select(RemoteCommand).where(RemoteCommand.device_id==transfer.device_id,RemoteCommand.owner_id==user.id,RemoteCommand.ownership_epoch==owner.epoch,RemoteCommand.status.in_(("pending","delivered"))).with_for_update())).all()
    for command in queued_commands: _command_event(db,command,"failed","system","ownership_changed")
    await db.execute(update(PushRegistration).where(PushRegistration.device_id==transfer.device_id,PushRegistration.ownership_epoch==owner.epoch,PushRegistration.status=="active").values(status="revoked"))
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
    return {"device_id":device_id,"separation_enabled":row.separation_enabled if row else False,"travel_guard_enabled":row.travel_guard_enabled if row else False,"battery_alert_threshold":row.battery_alert_threshold if row else 15,"safe_zones":"owner_api_available","ble_runtime":"disabled_pending_platform_safety_validation"}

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
    return {"device_id":device_id,"separation_enabled":row.separation_enabled,"travel_guard_enabled":row.travel_guard_enabled,"battery_alert_threshold":row.battery_alert_threshold,"safe_zones":"owner_api_available","ble_runtime":"disabled_pending_platform_safety_validation"}

async def require_safe_zone_monitoring(device_id:UUID,owner:DeviceOwnership,user:User,db:AsyncSession):
    consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)).order_by(desc(ConsentRecord.granted_at)).limit(1))
    if not consent:
        raise HTTPException(403,detail={"code":"location_consent_required","message":"Grant location-sync consent before enabling a safe zone."})
    permitted=(select(DeviceInstallation.id).join(DevicePermission,DevicePermission.installation_id==DeviceInstallation.id).join(DeviceKey,DeviceKey.installation_id==DeviceInstallation.id).where(DeviceInstallation.device_id==device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DeviceKey.status=="active",DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None)))
    if not await db.scalar(permitted.limit(1)):
        raise HTTPException(403,detail={"code":"location_permission_required","message":"An active enrolled installation with location permission is required."})

def safe_zone_output(zone:SafeZone,latitude:float,longitude:float,monitoring_state:str):
    return {"id":zone.id,"device_id":zone.device_id,"name":zone.name,"latitude":float(latitude),"longitude":float(longitude),"radius_m":zone.radius_m,"enabled":zone.enabled,"notify_entry":zone.notify_entry,"notify_exit":zone.notify_exit,"monitoring_state":monitoring_state,"last_observed_at":zone.last_observed_at,"created_at":zone.created_at,"updated_at":zone.updated_at}

@app.get("/api/v1/devices/{device_id}/safe-zones")
async def list_safe_zones(device_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"safe_zone_read",account=str(user.id),device=str(device_id),limit=120,window=3600)
    # Keep reported monitoring state consistent with consent withdrawal and
    # serialize the resource read with ownership transfer below.
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)).limit(1))
    permission=await db.scalar(select(DevicePermission.id).join(DeviceInstallation,DeviceInstallation.id==DevicePermission.installation_id).join(DeviceKey,DeviceKey.installation_id==DeviceInstallation.id).where(DeviceInstallation.device_id==device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DeviceKey.status=="active",DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None)).limit(1))
    availability="armed_waiting_for_consented_report" if consent and permission else "paused_consent" if not consent else "paused_permission"
    geom=cast(SafeZone.center,Geometry(srid=4326))
    rows=(await db.execute(select(SafeZone,func.ST_Y(geom),func.ST_X(geom)).where(SafeZone.device_id==device_id,SafeZone.owner_id==user.id,SafeZone.ownership_epoch==owner.epoch).order_by(SafeZone.created_at))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="safe_zone.list",actor_id=user.id))
    return {"device_id":device_id,"ownership_epoch":owner.epoch,"monitoring_state":availability,"items":[safe_zone_output(zone,lat,lon,availability if zone.enabled else "disabled") for zone,lat,lon in rows]}

@app.post("/api/v1/devices/{device_id}/safe-zones",status_code=201)
async def create_safe_zone(device_id:UUID,body:SafeZoneCreate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"safe_zone_write",account=str(user.id),device=str(device_id),limit=20,window=3600)
    # Use the same account lock as consent changes and location uploads so an
    # enabled zone cannot commit after a concurrent consent revocation.
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    count=await db.scalar(select(func.count(SafeZone.id)).where(SafeZone.owner_id==user.id,SafeZone.device_id==device_id,SafeZone.ownership_epoch==owner.epoch))
    if int(count or 0)>=20: raise HTTPException(409,detail={"code":"safe_zone_limit","message":"A device can have up to 20 saved safe zones."})
    if body.enabled: await require_safe_zone_monitoring(device_id,owner,user,db)
    name=" ".join(body.name.split())
    if not name: raise HTTPException(422,"Safe-zone name is required")
    zone=SafeZone(owner_id=user.id,device_id=device_id,ownership_epoch=owner.epoch,name=name,center=WKTElement(f"POINT({body.longitude} {body.latitude})",srid=4326),radius_m=body.radius_m,enabled=body.enabled,notify_entry=body.notify_entry,notify_exit=body.notify_exit)
    db.add(zone);db.add(ApiAuditLog(request_id=request.state.request_id,action="safe_zone.created",actor_id=user.id));await db.flush()
    return {"id":zone.id,"device_id":device_id,"name":zone.name,"latitude":body.latitude,"longitude":body.longitude,"radius_m":zone.radius_m,"enabled":zone.enabled,"notify_entry":zone.notify_entry,"notify_exit":zone.notify_exit,"monitoring_state":"armed_waiting_for_consented_report" if zone.enabled else "disabled","last_observed_at":None,"created_at":zone.created_at,"updated_at":zone.updated_at}

@app.put("/api/v1/devices/{device_id}/safe-zones/{zone_id}")
async def update_safe_zone(device_id:UUID,zone_id:UUID,body:SafeZoneUpdate,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"safe_zone_write",account=str(user.id),device=str(device_id),limit=40,window=3600)
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    zone=await db.scalar(select(SafeZone).where(SafeZone.id==zone_id,SafeZone.device_id==device_id,SafeZone.owner_id==user.id,SafeZone.ownership_epoch==owner.epoch).with_for_update())
    if not zone: raise HTTPException(404,"Resource not found")
    if body.enabled: await require_safe_zone_monitoring(device_id,owner,user,db)
    name=" ".join(body.name.split())
    if not name: raise HTTPException(422,"Safe-zone name is required")
    geometry_changed=(zone.radius_m!=body.radius_m or abs(body.latitude-float(await db.scalar(select(func.ST_Y(cast(SafeZone.center,Geometry(srid=4326)))).where(SafeZone.id==zone.id))))>1e-7 or abs(body.longitude-float(await db.scalar(select(func.ST_X(cast(SafeZone.center,Geometry(srid=4326)))).where(SafeZone.id==zone.id))))>1e-7)
    if geometry_changed or zone.enabled!=body.enabled:
        # Re-baseline on edit/enable so a user changing a circle cannot create
        # a synthetic arrival/departure event from the previous geometry.
        zone.last_state="unknown";zone.last_observed_at=None
    zone.name=name;zone.center=WKTElement(f"POINT({body.longitude} {body.latitude})",srid=4326);zone.radius_m=body.radius_m;zone.enabled=body.enabled;zone.notify_entry=body.notify_entry;zone.notify_exit=body.notify_exit
    db.add(ApiAuditLog(request_id=request.state.request_id,action="safe_zone.updated",actor_id=user.id));await db.flush()
    return {"id":zone.id,"device_id":device_id,"name":zone.name,"latitude":body.latitude,"longitude":body.longitude,"radius_m":zone.radius_m,"enabled":zone.enabled,"notify_entry":zone.notify_entry,"notify_exit":zone.notify_exit,"monitoring_state":"armed_waiting_for_consented_report" if zone.enabled else "disabled","last_observed_at":zone.last_observed_at,"created_at":zone.created_at,"updated_at":zone.updated_at}

@app.delete("/api/v1/devices/{device_id}/safe-zones/{zone_id}")
async def delete_safe_zone(device_id:UUID,zone_id:UUID,request:Request,user:User=Depends(current_user),db:AsyncSession=Depends(db_session)):
    await rate_limit(request,"safe_zone_write",account=str(user.id),device=str(device_id),limit=40,window=3600)
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    zone=await db.scalar(select(SafeZone).where(SafeZone.id==zone_id,SafeZone.device_id==device_id,SafeZone.owner_id==user.id,SafeZone.ownership_epoch==owner.epoch).with_for_update())
    if not zone: raise HTTPException(404,"Resource not found")
    await db.delete(zone);db.add(ApiAuditLog(request_id=request.state.request_id,action="safe_zone.deleted",actor_id=user.id))
    return {"status":"deleted","zone_id":zone_id}

@app.get("/api/v1/devices/{device_id}/geofence-alerts")
async def list_geofence_alerts(device_id:UUID,request:Request,response:Response,user:User=Depends(current_user),db:AsyncSession=Depends(db_session),limit:int=Query(default=50,ge=1,le=100)):
    await rate_limit(request,"geofence_alert_read",account=str(user.id),device=str(device_id),limit=120,window=3600)
    response.headers["Cache-Control"]="no-store"
    # Serialize this privacy-sensitive read with consent withdrawal; a report
    # read started after withdrawal commits must not return alert history.
    await db.scalar(select(User.id).where(User.id==user.id).with_for_update())
    owner=await db.scalar(select(DeviceOwnership).where(DeviceOwnership.device_id==device_id,DeviceOwnership.user_id==user.id,DeviceOwnership.ended_at.is_(None)).with_for_update())
    if not owner: raise HTTPException(404,"Resource not found")
    consent=await db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id==user.id,ConsentRecord.purpose=="location",ConsentRecord.granted_at.is_not(None),ConsentRecord.revoked_at.is_(None)).limit(1))
    permitted=select(DevicePermission.id).join(DeviceInstallation,DeviceInstallation.id==DevicePermission.installation_id).join(DeviceKey,DeviceKey.installation_id==DeviceInstallation.id).where(DeviceInstallation.device_id==device_id,DeviceInstallation.ownership_id==owner.id,DeviceInstallation.status=="active",DeviceKey.status=="active",DevicePermission.purpose=="location",DevicePermission.granted_at.is_not(None),DevicePermission.revoked_at.is_(None))
    if not consent: raise HTTPException(403,detail={"code":"location_consent_required","message":"Location consent is required to read geofence alerts."})
    if not await db.scalar(permitted.limit(1)): raise HTTPException(403,detail={"code":"location_permission_required","message":"Active installation location permission is required."})
    cutoff=datetime.now(timezone.utc)-timedelta(days=min(int(user.location_history_retention_days or 7),settings.location_history_days))
    rows=(await db.execute(select(GeofenceAlert,SafeZone.name,Notification.id).join(SafeZone,SafeZone.id==GeofenceAlert.zone_id).outerjoin(Notification,Notification.source_event_id==GeofenceAlert.id).where(GeofenceAlert.device_id==device_id,GeofenceAlert.owner_id==user.id,GeofenceAlert.ownership_epoch==owner.epoch,GeofenceAlert.observed_at>=cutoff).order_by(desc(GeofenceAlert.observed_at),desc(GeofenceAlert.id)).limit(limit))).all()
    db.add(ApiAuditLog(request_id=request.state.request_id,action="geofence.alerts_read",actor_id=user.id))
    return {"items":[{"id":alert.id,"zone_id":alert.zone_id,"zone_name":name,"transition":alert.transition,"observed_at":alert.observed_at,"received_at":alert.occurred_at,"accuracy_m":alert.accuracy_m,"distance_m":alert.distance_m,"notification_queued":notification_id is not None} for alert,name,notification_id in rows],"retention_days":min(int(user.location_history_retention_days or 7),settings.location_history_days)}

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
