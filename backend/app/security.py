from ipaddress import ip_address,ip_network
from uuid import UUID
import jwt
from fastapi import Depends,Header,HTTPException,Request,Cookie
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .config import settings
from .db import SessionLocal
from .models import User,UserSession,UserRole,SecurityEvent
from .services import digest

async def db_dependency():
    async with SessionLocal() as db:
        async with db.begin(): yield db

def client_ip(request:Request)->str:
    # Forwarded headers are ignored unless the immediate peer is an explicitly trusted proxy.
    peer=request.client.host if request.client else "127.0.0.1"
    try: addr=ip_address(peer)
    except ValueError: return "127.0.0.1"
    trusted=[ip_network(item.strip()) for item in settings.trusted_proxy_cidrs.split(",") if item.strip()]
    if addr not in trusted: return peer
    forwarded=request.headers.get("X-Forwarded-For")
    if not forwarded: return peer
    first=forwarded.split(",")[0].strip()
    try: return str(ip_address(first))
    except ValueError: return peer

async def principal(request:Request,authorization:str|None=Header(default=None),access_token:str|None=Cookie(default=None),db:AsyncSession=Depends(db_dependency)):
    token=None;cookie=False
    if authorization and authorization.startswith("Bearer "): token=authorization[7:]
    elif access_token: token=access_token;cookie=True
    if not token: raise HTTPException(401,"Authentication required")
    try:
        claims=jwt.decode(token,settings.token_signing_key,algorithms=["HS256"],issuer="traceback-ai",audience="traceback-api")
        sid=UUID(claims["sid"]);uid=UUID(claims["sub"])
    except (jwt.InvalidTokenError,KeyError,ValueError,TypeError): raise HTTPException(401,"Invalid session")
    session=await db.scalar(select(UserSession).where(UserSession.id==sid,UserSession.user_id==uid,UserSession.revoked_at.is_(None),UserSession.access_hash==digest(token)))
    if not session: raise HTTPException(401,"Invalid session")
    if cookie and request.method not in {"GET","HEAD","OPTIONS"}:
        csrf=request.headers.get("X-CSRF-Token","")
        if not session.csrf_hash or not csrf or not __import__("hmac").compare_digest(session.csrf_hash,digest(csrf)):
            raise HTTPException(403,"CSRF validation failed")
    user=await db.get(User,uid)
    if not user or user.status!="active": raise HTTPException(401,"Invalid session")
    roles=list((await db.scalars(select(UserRole.role).where(UserRole.user_id==uid))).all())
    request.state.session=session
    request.state.access_token_expires_at=int(claims["exp"])
    return user,roles

def require_role(*allowed):
    async def dependency(actor=Depends(principal)):
        user,roles=actor
        if not set(roles).intersection(allowed): raise HTTPException(403,"Insufficient privileges")
        return user,roles
    return dependency

async def rate_limit(request:Request,route:str,account:str|None=None,device:str|None=None,limit:int=60,window:int=60,account_limit:int|None=None):
    from .main import redis
    dims=[("ip",client_ip(request))]
    if account: dims.append(("account",account))
    if device: dims.append(("device",device))
    for kind,value in dims:
        key=f"rl:{route}:{kind}:{digest(value)}"
        count=await redis.incr(key)
        if count==1: await redis.expire(key,window)
        dimension_limit=account_limit if kind=="account" and account_limit is not None else limit
        if count>dimension_limit:
            remaining=await redis.ttl(key)
            raise HTTPException(429,"Rate limit exceeded",headers={"Retry-After":str(max(1,remaining))})
