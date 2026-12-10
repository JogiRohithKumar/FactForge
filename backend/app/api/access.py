from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.api.routes.auth import bearer,current_account
from app.core.config import get_settings
from app.db.database import get_db
from app.db.models import Investigation,Account

def actor(credentials:HTTPAuthorizationCredentials|None=Depends(bearer),db:Session=Depends(get_db)):
    settings=get_settings()
    if credentials is None and settings.allow_anonymous_local and not settings.is_production:
        return None
    return current_account(credentials,db)

def owned_case(db,case_id,account):
    case=db.get(Investigation,case_id)
    if not case or case.owner_id!=(account.id if account else None):
        raise HTTPException(404,"Investigation not found")
    return case


def legacy_local():
    settings=get_settings()
    if settings.is_production or not settings.allow_anonymous_local:
        raise HTTPException(410,"Legacy classifier API disabled; use investigations")
