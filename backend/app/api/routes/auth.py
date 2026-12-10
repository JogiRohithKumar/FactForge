"""Local account authentication; resource authorization is a separate release gate."""
import hashlib
import secrets
import re
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.services.evidence_cache import connection,admit
from app.db.models import Account, AccountSession

router=APIRouter(prefix="/api/v1/auth",tags=["authentication"])
bearer=HTTPBearer(auto_error=False)

class Credentials(BaseModel):
    username: str=Field(min_length=3,max_length=80)
    password: str=Field(min_length=12,max_length=128)

def password_hash(password,salt=None):
    salt=salt or secrets.token_bytes(16)
    digest=hashlib.scrypt(password.encode(),salt=salt,n=32768,r=8,p=1,maxmem=64*1024*1024)
    return salt.hex()+":"+digest.hex()

def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()

def current_account(credentials: HTTPAuthorizationCredentials|None=Depends(bearer),db:Session=Depends(get_db)):
    if not credentials or len(credentials.credentials)>128:
        raise HTTPException(401,"Authentication required")
    session=db.get(AccountSession,token_hash(credentials.credentials))
    if not session or session.expires_at.replace(tzinfo=timezone.utc)<=datetime.now(timezone.utc):
        raise HTTPException(401,"Invalid or expired session")
    account=db.get(Account,session.account_id)
    if not account:
        raise HTTPException(401,"Invalid session")
    return account

def throttle(request:Request):
    # Use the actual peer, not an untrusted forwarded header.
    peer=request.client.host if request.client else "unknown"
    try:
        with connection() as cache:
            allowed=admit(cache,"auth:global",60) and admit(cache,"auth:peer:"+peer,10)
    except Exception:
        raise HTTPException(503,"Authentication rate limiter unavailable")
    if not allowed:
        raise HTTPException(429,"Too many authentication requests",headers={"Retry-After":"60"})

@router.post("/register",status_code=201,dependencies=[Depends(throttle)])
def register(body:Credentials,db:Session=Depends(get_db)):
    username=body.username.lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,80}",username):
        raise HTTPException(422,"Invalid username")
    account=Account(username=username,password_hash=password_hash(body.password))
    db.add(account)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,"Username unavailable")
    return {"id":account.id,"username":account.username}

@router.post("/login",dependencies=[Depends(throttle)])
def login(body:Credentials,db:Session=Depends(get_db)):
    account=db.scalar(select(Account).where(Account.username==body.username.lower()))
    stored=account.password_hash if account else "00"*16+":"+"00"*64
    candidate=password_hash(body.password,bytes.fromhex(stored.split(":")[0]))
    if not secrets.compare_digest(candidate,stored) or not account:
        raise HTTPException(401,"Invalid credentials")
    token=secrets.token_urlsafe(32)
    db.execute(delete(AccountSession).where(AccountSession.expires_at<=datetime.now(timezone.utc)))
    db.add(AccountSession(token_hash=token_hash(token),account_id=account.id,expires_at=datetime.now(timezone.utc)+timedelta(hours=8)))
    db.commit()
    return {"access_token":token,"token_type":"bearer","expires_in":28800}

@router.get("/me")
def me(account:Account=Depends(current_account)):
    return {"id":account.id,"username":account.username}

@router.post("/logout")
def logout(account:Account=Depends(current_account),credentials:HTTPAuthorizationCredentials=Depends(bearer),db:Session=Depends(get_db)):
    db.execute(delete(AccountSession).where(AccountSession.token_hash==token_hash(credentials.credentials),AccountSession.account_id==account.id))
    db.commit()
    return {"revoked":True}
