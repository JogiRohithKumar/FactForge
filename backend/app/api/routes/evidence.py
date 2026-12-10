from app.api.access import actor, owned_case
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import EvidenceRun,SourceDocument,EvidenceReview
from app.api.routes.auth import current_account
from pydantic import BaseModel, Field
from typing import Literal
from app.workers.tasks import execute_evidence

from app.services.evidence_cache import connection,admit

router=APIRouter(prefix="/api/v1",tags=["evidence"])

@router.post("/documents/{document_id}/claims/{claim_id}/evidence",status_code=202)
def start(document_id:str,claim_id:str,db: Session = Depends(get_db), account=Depends(actor)):
    doc=db.get(SourceDocument,document_id)
    if not doc:
        raise HTTPException(404,"Claim not found")
    owned_case(db,doc.investigation_id,account)
    if not any(c["id"]==claim_id for c in json.loads(doc.claims_json)):
        raise HTTPException(404,"Claim not found")
    try:
        with connection() as cache:
            allowed=admit(cache,"global")
    except Exception:
        raise HTTPException(503,"Rate limiter unavailable")
    if not allowed:
        raise HTTPException(429,"Evidence request limit reached")
    run=EvidenceRun(document_id=document_id,claim_id=claim_id)
    db.add(run)
    db.commit()
    db.refresh(run)
    try:
        execute_evidence.delay(run.id)
    except Exception:
        # Durable queued record will be dispatched by the recovery scheduler.
        pass
    return {"id":run.id,"status":run.status}

@router.get("/evidence/{run_id}")
def read(run_id:str,db: Session = Depends(get_db), account=Depends(actor)):
    run=db.get(EvidenceRun,run_id)
    if not run:
        raise HTTPException(404,"Evidence run not found")
    doc=db.get(SourceDocument,run.document_id)
    if not doc:
        raise HTTPException(404,"Evidence run not found")
    owned_case(db,doc.investigation_id,account)
    return {"id":run.id,"status":run.status,"result":json.loads(run.result_json) if run.result_json else None}


class ReviewInput(BaseModel):
    decision: Literal["approve", "reject", "needs_more_evidence"]
    rationale: str = Field(min_length=1, max_length=4000)

def owned_run(db, run_id, account):
    run = db.get(EvidenceRun, run_id)
    doc = db.get(SourceDocument, run.document_id) if run else None
    if not doc:
        raise HTTPException(404, "Evidence run not found")
    owned_case(db, doc.investigation_id, account)
    return run

def review_data(review):
    return {"id": review.id, "decision": review.decision, "rationale": review.rationale,
            "account_id": review.account_id, "created_at": review.created_at}

@router.get("/documents/{document_id}/evidence")
def history(document_id: str, db: Session = Depends(get_db), account=Depends(actor)):
    doc = db.get(SourceDocument, document_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    owned_case(db, doc.investigation_id, account)
    runs = db.query(EvidenceRun).filter_by(document_id=document_id).order_by(EvidenceRun.created_at.desc(), EvidenceRun.id.desc()).limit(100).all()
    return {"items": [{"id": r.id, "claim_id": r.claim_id, "status": r.status} for r in runs]}

@router.get("/evidence/{run_id}/reviews")
def reviews(run_id: str, db: Session = Depends(get_db), account=Depends(current_account)):
    owned_run(db, run_id, account)
    rows = db.query(EvidenceReview).filter_by(run_id=run_id).order_by(EvidenceReview.created_at.desc(), EvidenceReview.id.desc()).limit(100).all()
    return {"items": [review_data(r) for r in rows]}

@router.post("/evidence/{run_id}/reviews", status_code=201)
def add_review(run_id: str, body: ReviewInput, db: Session = Depends(get_db), account=Depends(current_account)):
    run = owned_run(db, run_id, account)
    if run.status != "succeeded":
        raise HTTPException(409, "Only completed evidence runs can be reviewed")
    if not body.rationale.strip():
        raise HTTPException(422, "Review rationale is required")
    review = EvidenceReview(run_id=run.id, account_id=account.id, decision=body.decision, rationale=body.rationale.strip())
    db.add(review)
    db.commit()
    db.refresh(review)
    return review_data(review)


@router.get("/evidence/{run_id}/report")
def report(run_id: str, db: Session = Depends(get_db), account=Depends(current_account)):
    from datetime import datetime, timezone
    from fastapi.responses import JSONResponse
    from fastapi.encoders import jsonable_encoder
    run = owned_run(db, run_id, account)
    if run.status != "succeeded":
        raise HTTPException(409, "Only completed evidence runs can be exported")
    doc = db.get(SourceDocument, run.document_id)
    case = owned_case(db, doc.investigation_id, account)
    claim = next((c for c in json.loads(doc.claims_json) if c["id"] == run.claim_id), None)
    if claim is None:
        raise HTTPException(409, "Original claim unavailable")
    rows = db.query(EvidenceReview).filter_by(run_id=run_id).order_by(EvidenceReview.created_at.desc(), EvidenceReview.id.desc()).limit(101).all()
    data = {"schema_version": 1, "generated_at": datetime.now(timezone.utc),
            "investigation": {"id": case.id, "title": case.title},
            "document": {"id": doc.id, "kind": doc.kind, "source_url": doc.source_url, "content_hash": doc.content_hash},
            "claim": claim, "run": {"id": run.id, "status": run.status, "created_at": run.created_at,
                                    "result": json.loads(run.result_json) if run.result_json else None},
            "reviews": [review_data(r) for r in rows[:100]], "reviews_truncated": len(rows) > 100,
            "limitations": ["Candidate assessments are not verified facts.", "Model scores are not calibrated truth probabilities.", "Human review does not override automated verdicts."]}
    return JSONResponse(jsonable_encoder(data), headers={"Cache-Control": "no-store"})
