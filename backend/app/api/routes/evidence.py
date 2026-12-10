from app.api.access import actor, owned_case
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import EvidenceRun,SourceDocument
from app.workers.tasks import execute_evidence

from app.services.evidence_cache import connection,admit

router=APIRouter(prefix="/api/v1",tags=["evidence"])

@router.post("/documents/{document_id}/claims/{claim_id}/evidence",status_code=202)
def start(document_id:str,claim_id:str,db: Session = Depends(get_db), account=Depends(actor)):
    doc=db.get(SourceDocument,document_id)
    if not doc or not any(c["id"]==claim_id for c in json.loads(doc.claims_json)):
        raise HTTPException(404,"Claim not found")
    owned_case(db,doc.investigation_id,account)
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
