import json
import os
import time
import pytest
from fastapi.testclient import TestClient
from app.db.database import SessionLocal
from app.db.models import Investigation,SourceDocument
from app.main import app

@pytest.mark.skipif(os.getenv("LIVE_EVIDENCE_INTEGRATION")!="1",reason="Requires running Compose worker and live search")
def test_broker_delivered_evidence():
    claim=os.getenv("LIVE_TEST_CLAIM","Earth orbits the Sun")
    cid="c"*64
    with SessionLocal.begin() as db:
        case=Investigation(title="Live evidence integration")
        db.add(case); db.flush()
        doc=SourceDocument(investigation_id=case.id,kind="text",content_hash="d"*64,chunks_json="[]",claims_json=json.dumps([{"id":cid,"text":claim}]))
        db.add(doc); db.flush(); did=doc.id
    with TestClient(app) as client:
        response=client.post(f"/api/v1/documents/{did}/claims/{cid}/evidence")
        assert response.status_code==202,response.text
        rid=response.json()["id"]
        deadline=time.monotonic()+240
        while time.monotonic()<deadline:
            response=client.get(f"/api/v1/evidence/{rid}")
            assert response.status_code==200
            run=response.json()
            if run["status"] in ("succeeded","failed"):
                break
            time.sleep(2)
        assert run["status"]=="succeeded",run
        result=run["result"]
        assert result["search_status"] in ("ok","partial")
        assert result["records"],"No discovered sources"
        assert result["ranked"],"No retrieved source content"
        assert all(r["content_hash"] and r["discovery"] for r in result["ranked"])
        if os.getenv("REQUIRE_LIVE_NLI")=="1":
            assessment=result["assessment"]
            assert assessment["stance_engine"]=="RelevanceGatedNLI",assessment
            assert assessment["evaluated_passages"]>0
            assert result["vector_matches"],result
            assert all(c["integrity_valid"] for c in assessment["citations"])
            print("Live verification:",claim,assessment["candidate_verdict"],assessment["verdict"])
            expected=os.getenv("EXPECTED_CANDIDATE_VERDICT")
            if expected:
                assert assessment["candidate_verdict"]==expected,assessment
            for c in assessment["citations"]:
                print("Evidence audit:",c["url"],c["stance"],c["model_score"],c.get("scope_flags"),c["quote"][:300])
