"""Synthetic data for disposable CI recovery drills only."""
import json
from app.db.database import SessionLocal
from app.db.models import Account, Investigation, SourceDocument, EvidenceRun, EvidenceReview
from app.api.routes.auth import password_hash

with SessionLocal.begin() as db:
    account = Account(username="recovery-check", password_hash=password_hash("recovery-test-password"))
    db.add(account)
    db.flush()
    case = Investigation(title="Recovery check", owner_id=account.id)
    db.add(case)
    db.flush()
    claim = {"id": "c"*64, "text": "Earth orbits the Sun."}
    doc = SourceDocument(investigation_id=case.id, kind="text", content_hash="d"*64, chunks_json="[]", claims_json=json.dumps([claim]))
    db.add(doc)
    db.flush()
    run = EvidenceRun(document_id=doc.id, claim_id=claim["id"], status="succeeded", result_json=json.dumps({"assessment":{"verdict":"insufficient_evidence"}}))
    db.add(run)
    db.flush()
    db.add(EvidenceReview(run_id=run.id, account_id=account.id, decision="needs_more_evidence", rationale="Recovery check review"))
