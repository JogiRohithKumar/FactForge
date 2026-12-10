import json
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import select, update, or_, and_
from app.db.database import SessionLocal
from app.db.models import VerificationJob, EvidenceRun
from app.services.ml_service import get_prediction
from app.workers.celery_app import celery_app

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 3

@celery_app.task(name="factforge.execute", acks_late=True, reject_on_worker_lost=True)
def execute(job_id):
    now = datetime.now(timezone.utc)
    with SessionLocal.begin() as db:
        job = db.execute(select(VerificationJob).where(VerificationJob.id == job_id).with_for_update()).scalar_one_or_none()
        if not job or job.status not in ("queued", "running"):
            return
        if job.status == "running" and job.lease_until and job.lease_until.replace(tzinfo=timezone.utc) > now:
            return
        if job.attempts >= MAX_ATTEMPTS:
            job.status = "failed"
            job.error = "Attempt limit reached"
            return
        job.attempts += 1
        attempt = job.attempts
        job.status = "running"
        job.progress = 10
        job.lease_until = now + timedelta(minutes=5)
        payload = job.input_text
    try:
        result = json.dumps({"engine": "legacy_experimental", "prediction": get_prediction(payload)})
        values = dict(status="succeeded", progress=100, result_json=result, error=None, lease_until=None)
    except Exception:
        log.exception("Job execution failed: %s", job_id)
        values = dict(status="queued" if attempt < MAX_ATTEMPTS else "failed", progress=0, error="Execution failed", lease_until=None)
    with SessionLocal.begin() as db:
        db.execute(update(VerificationJob).where(VerificationJob.id == job_id, VerificationJob.attempts == attempt, VerificationJob.status == "running").values(**values))

@celery_app.task(name="factforge.recover")
def recover():
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        ids = db.scalars(select(VerificationJob.id).where(or_(VerificationJob.status == "queued", and_(VerificationJob.status == "running", VerificationJob.lease_until <= now))).limit(100)).all()
    for job_id in ids:
        execute.delay(job_id)
    with SessionLocal() as db:
        evidence_ids=db.scalars(select(EvidenceRun.id).where(or_(EvidenceRun.status=='queued',and_(EvidenceRun.status=='running',EvidenceRun.lease_until<=now))).limit(100)).all()
    for run_id in evidence_ids:
        execute_evidence.delay(run_id)


@celery_app.task(name="factforge.evidence", soft_time_limit=150, time_limit=180, acks_late=True, reject_on_worker_lost=True)
def execute_evidence(run_id):
    import os
    from app.db.models import SourceDocument
    from app.services.evidence_pipeline import pipeline
    from app.services.evidence_vectors import store_vectors
    from app.services.claim_similarity import encoder
    now=datetime.now(timezone.utc)
    with SessionLocal.begin() as db:
        run=db.execute(select(EvidenceRun).where(EvidenceRun.id==run_id).with_for_update()).scalar_one_or_none()
        if not run or run.status not in ("queued","running"):
            return
        if run.status=="running" and run.lease_until and run.lease_until.replace(tzinfo=timezone.utc)>now:
            return
        if run.attempts>=MAX_ATTEMPTS:
            run.status="failed"
            return
        run.attempts+=1
        attempt=run.attempts
        doc=db.get(SourceDocument,run.document_id)
        claim=next((c["text"] for c in json.loads(doc.claims_json) if c["id"]==run.claim_id),None)
        run.status="running"
        run.lease_until=now+timedelta(seconds=195)
    try:
        model=encoder() if os.getenv("CLAIM_ENCODER_PATH") else None
        result=pipeline(claim,model=model)
        status="succeeded" if result["search_status"] in ("ok","partial") else "queued" if result["search_status"]=="failed" and attempt<MAX_ATTEMPTS else "failed"
        with SessionLocal.begin() as db:
            run=db.execute(select(EvidenceRun).where(EvidenceRun.id==run_id).with_for_update()).scalar_one()
            if run.attempts!=attempt or run.status!="running":
                return
            if model is not None and status=="succeeded":
                result["vector_matches"]=store_vectors(db,run_id,result["ranked"],model,claim)
            run.status=status
            run.result_json=json.dumps(result)
            run.lease_until=None
    except Exception:
        log.exception("Evidence run failed: %s",run_id)
        with SessionLocal.begin() as db:
            db.execute(update(EvidenceRun).where(EvidenceRun.id==run_id,EvidenceRun.attempts==attempt,EvidenceRun.status=="running").values(status="queued" if attempt<MAX_ATTEMPTS else "failed",lease_until=None,result_json=json.dumps({"error":"Evidence retrieval failed"})))
