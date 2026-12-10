from app.api.access import actor, owned_case
from app.api.routes.auth import bearer,current_account
from fastapi.security import HTTPAuthorizationCredentials
import json
import logging
import time
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.database import get_db, SessionLocal
from app.db.models import Investigation, VerificationJob
from app.workers.tasks import execute

router = APIRouter(prefix="/api/v1", tags=["investigations"])
log = logging.getLogger(__name__)

class CaseInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)

class JobInput(BaseModel):
    text: str = Field(min_length=20, max_length=20000)
    idempotency_key: str = Field(min_length=1, max_length=128)

def snapshot(job):
    return {"id": job.id, "investigation_id": job.investigation_id, "status": job.status,
            "progress": job.progress, "attempts": job.attempts, "error": job.error,
            "result": json.loads(job.result_json) if job.result_json else None}

@router.post("/investigations", status_code=201)
def create_case(body: CaseInput, db: Session = Depends(get_db), account=Depends(actor)):
    case = Investigation(title=body.title,owner_id=account.id if account else None)
    db.add(case)
    db.commit()
    db.refresh(case)
    return {"id": case.id, "title": case.title}

@router.get("/investigations")
def list_cases(q: str = Query("", max_length=200), limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0, le=10000), db: Session = Depends(get_db), account=Depends(actor)):
    query = select(Investigation).where(Investigation.owner_id == (account.id if account else None))
    if q.strip():
        query = query.where(Investigation.title.icontains(q.strip(), autoescape=True))
    cases = db.scalars(query.order_by(Investigation.created_at.desc(), Investigation.id.desc()).offset(offset).limit(limit+1)).all()
    return {"items":[{"id":c.id,"title":c.title,"created_at":c.created_at.isoformat()} for c in cases[:limit]],"next_offset":offset+limit if len(cases)>limit else None}

@router.get("/investigations/{case_id}")
def read_case(case_id: str, db: Session = Depends(get_db), account=Depends(actor)):
    case = owned_case(db,case_id,account)
    return {"id": case.id, "title": case.title}

@router.post("/investigations/{case_id}/jobs", status_code=202)
def submit(case_id: str, body: JobInput, db: Session = Depends(get_db), account=Depends(actor)):
    owned_case(db,case_id,account)
    query = select(VerificationJob).where(VerificationJob.investigation_id == case_id, VerificationJob.idempotency_key == body.idempotency_key)
    job = db.scalar(query)
    if not job:
        job = VerificationJob(investigation_id=case_id, idempotency_key=body.idempotency_key, input_text=body.text)
        db.add(job)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            job = db.scalar(query)
            if not job:
                raise
    if job.input_text != body.text:
        raise HTTPException(409, "Idempotency key already used with different input")
    result = snapshot(job)
    if job.status == "queued":
        try:
            execute.delay(job.id)
        except Exception:
            log.exception("Dispatch failed; recovery scheduler will retry")
    return result

@router.get("/jobs/{job_id}")
def read_job(job_id: str, db: Session = Depends(get_db), account=Depends(actor)):
    job = db.get(VerificationJob, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    owned_case(db,job.investigation_id,account)
    return snapshot(job)

@router.get("/jobs/{job_id}/events")
def events(job_id: str, db: Session = Depends(get_db), account=Depends(actor), credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    job=db.get(VerificationJob,job_id)
    if not job:
        raise HTTPException(404,"Job not found")
    owned_case(db,job.investigation_id,account)
    owner_id=account.id if account else None
    db.close()
    def stream():
        previous = None
        for _ in range(120):
            with SessionLocal() as session:
                if owner_id is not None:
                    try:
                        if current_account(credentials,session).id!=owner_id:
                            return
                    except HTTPException:
                        return
                job = session.get(VerificationJob, job_id)
                if not job:
                    return
                case=session.get(Investigation,job.investigation_id)
                if not case or case.owner_id!=owner_id:
                    return
                data = snapshot(job)
            if data != previous:
                yield "data: " + json.dumps(data) + "\n\n"
                previous = data
            else:
                yield ": heartbeat\n\n"
            if data["status"] in ("succeeded", "failed"):
                return
            time.sleep(1)
    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control":"no-cache", "X-Accel-Buffering":"no"})
