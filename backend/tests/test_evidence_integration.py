import os
import json
import uuid
from datetime import datetime,timedelta,timezone
import numpy as np
import pytest
from fastapi.testclient import TestClient
from app.db.database import SessionLocal
from app.db.models import Investigation,SourceDocument,EvidenceRun
from app.services.evidence_cache import connection,admit,cached_discovery
from app.services.evidence_vectors import store_vectors
from app.workers import tasks
from app.main import app

pytestmark=pytest.mark.skipif(os.getenv("EVIDENCE_INTEGRATION")!="1",reason="Requires Compose services")

class Encoder:
    def encode(self,items,**kwargs):
        return np.array([np.eye(384)[0] if "earth" in item.lower() else np.eye(384)[1] for item in items])

def test_pipeline(monkeypatch):
    from app.services import evidence_pipeline
    claim="Earth orbits the Sun"
    cid="a"*64
    with SessionLocal.begin() as db:
        case=Investigation(title="Integration test")
        db.add(case); db.flush()
        doc=SourceDocument(investigation_id=case.id,kind="text",content_hash="b"*64,chunks_json="[]",claims_json=json.dumps([{"id":cid,"text":claim}]))
        db.add(doc); db.flush(); did=doc.id
    monkeypatch.setattr(tasks.execute_evidence,"delay",lambda rid:None)
    with connection() as redis:
        import hashlib
        redis.delete("factforge:evidence:limit:"+hashlib.sha256(b"global").hexdigest())
    with TestClient(app) as client:
        response=client.post(f"/api/v1/documents/{did}/claims/{cid}/evidence")
        assert response.status_code==202,response.text
        rid=response.json()["id"]
        monkeypatch.setattr(evidence_pipeline,"pipeline",lambda *a,**kw:{"search_status":"ok","ranked":[{"url":"https://example.org/earth","excerpt":"Earth orbits the Sun"}],"records":[]})
        tasks.execute_evidence.run(rid)
        assert client.get(f"/api/v1/evidence/{rid}").json()["status"]=="succeeded"
        with SessionLocal.begin() as db:
            matches=store_vectors(db,rid,[{"url":"https://example.org/earth","excerpt":"Earth orbits the Sun"},{"url":"https://example.org/cake","excerpt":"Cake is sweet"}],Encoder(),claim)
            assert matches[0]["url"].endswith("/earth")
            assert matches[0]["similarity"]>0.99
            run=db.get(EvidenceRun,rid)
            run.status="running"; run.lease_until=datetime.now(timezone.utc)-timedelta(seconds=1)
        dispatched=[]
        monkeypatch.setattr(tasks.execute_evidence,"delay",dispatched.append)
        tasks.recover.run()
        assert rid in dispatched
        tasks.execute_evidence.run(rid)
        with SessionLocal() as db:
            assert db.get(EvidenceRun,rid).attempts==2
        assert client.get(f"/api/v1/evidence/{rid}").json()["status"]=="succeeded"

def test_redis():
    scope=str(uuid.uuid4())
    with connection() as redis:
        assert admit(redis,scope,2)
        assert admit(redis,scope,2)
        assert not admit(redis,scope,2)
        calls=[]
        def discover(claim,providers):
            calls.append(claim)
            return {"status":"ok","hits":[],"runs":[]}
        assert cached_discovery(redis,scope,[],discover)==cached_discovery(redis,scope,[],discover)
        assert len(calls)==1
