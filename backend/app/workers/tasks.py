import json
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import select, update, or_, and_
from app.db.database import SessionLocal
from app.db.models import VerificationJob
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


@celery_app.task(name="factforge.evidence", soft_time_limit=150, time_limit=180)
def execute_evidence(run_id):
    from app.db.models import EvidenceRun, SourceDocument
    from app.services.evidence_pipeline import pipeline
    with SessionLocal.begin() as db:
        run=db.execute(select(EvidenceRun).where(EvidenceRun.id==run_id).with_for_update()).scalar_one_or_none()
        if not run or run.status!="queued":
            return
        doc=db.get(SourceDocument,run.document_id)
        claim=next((c["text"] for c in json.loads(doc.claims_json) if c["id"]==run.claim_id),None)
        run.status="running"
    try:
        result=pipeline(claim)
        status="succeeded" if result["search_status"] in ("ok","partial") else "failed"
    except Exception:
        result={"error":"Evidence retrieval failed"}
        status="failed"
    with SessionLocal.begin() as db:
        db.execute(update(EvidenceRun).where(EvidenceRun.id==run_id,EvidenceRun.status=="running").values(status=status,result_json=json.dumps(result)))
