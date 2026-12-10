from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.db.database import Base,get_db
from app.db.models import Investigation,SourceDocument,EvidenceRun,VerificationJob
from app.core.config import get_settings
from datetime import datetime,timedelta,timezone
from app.db.models import AccountSession
from app.api.routes.auth import token_hash

def test_resource_isolation():
    engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions=sessionmaker(bind=engine)
    def override():
        with sessions() as db:
            yield db
    from app.api.routes.auth import throttle
    app.dependency_overrides[throttle]=lambda:None
    app.dependency_overrides[get_db]=override
    settings=get_settings()
    previous=settings.allow_anonymous_local
    settings.allow_anonymous_local=False
    try:
        with TestClient(app) as client:
            def account(name):
                body={"username":name,"password":"long-test-password"}
                assert client.post("/api/v1/auth/register",json=body).status_code==201
                token=client.post("/api/v1/auth/login",json=body).json()["access_token"]
                return {"Authorization":"Bearer "+token}
            a,b=account("owner-a"),account("owner-b")
            base="/api/v1"
            assert client.get(base+"/investigations").status_code==401
            response=client.post(base+"/investigations",json={"title":"Private case"},headers=a)
            assert response.status_code==201
            case=response.json()["id"]
            with sessions() as db:
                legacy=Investigation(title="Legacy")
                doc=SourceDocument(investigation_id=case,kind="text",content_hash="a"*64,chunks_json="[]",claims_json='[{"id":"claim"}]')
                job=VerificationJob(investigation_id=case,idempotency_key="test",input_text="Private statement",status="succeeded")
                db.add_all([legacy,doc,job])
                db.flush()
                run=EvidenceRun(document_id=doc.id,claim_id="claim",status="succeeded",result_json='{"assessment":{"verdict":"insufficient_evidence"}}')
                db.add(run)
                db.commit()
                paths=[f"/investigations/{case}",f"/investigations/{legacy.id}",f"/documents/{doc.id}",f"/jobs/{job.id}",f"/jobs/{job.id}/events",f"/evidence/{run.id}"]
                doc_id=doc.id
            for path in paths:
                assert client.get(base+path,headers=b).status_code==404
                assert client.get(base+path).status_code==401
            assert client.get(base+"/investigations",headers=b).json()["items"]==[]
            assert client.get(base+"/investigations",headers=a).json()["items"][0]["id"]==case
            assert client.get(base+paths[2],headers=a).status_code==200
            assert client.post(base+f"/documents/{doc_id}/claims/claim/evidence",headers=b).status_code==404
            for claim_id in ("claim", "missing"):
                denied=client.post(base+f"/documents/{doc_id}/claims/{claim_id}/evidence",headers=b)
                assert denied.status_code==404
                assert denied.json()=={"detail":"Investigation not found"}
            assert client.post(base+f"/investigations/{case}/documents/text",json={"text":"Private"},headers=b).status_code==404
            review_path=base+paths[-1]+"/reviews"
            payload={"decision":"approve","rationale":"Reviewed candidate evidence"}
            assert client.post(review_path,json=payload,headers=b).status_code==404
            assert client.get(review_path,headers=b).status_code==404
            assert client.post(review_path,json=payload).status_code==401
            assert client.post(review_path,json=payload,headers=a).status_code==201
            assert client.get(review_path,headers=a).json()["items"][0]["rationale"]==payload["rationale"]
            assert client.get(base+paths[-1],headers=a).json()["result"]["assessment"]["verdict"]=="insufficient_evidence"
            report_path=base+paths[-1]+"/report"
            assert client.get(report_path,headers=b).status_code==404
            assert client.get(report_path).status_code==401
            report=client.get(report_path,headers=a)
            assert report.status_code==200
            assert report.json()["reviews"][0]["decision"]=="approve"
            assert report.json()["run"]["result"]["assessment"]["verdict"]=="insufficient_evidence"
            assert client.get(base+f"/documents/{doc_id}/evidence",headers=a).json()["items"][0]["status"]=="succeeded"
            assert client.get(base+f"/documents/{doc_id}/evidence",headers=b).status_code==404
            with sessions() as db:
                session=db.get(AccountSession,token_hash(a["Authorization"].split()[1]))
                session.expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)
                db.commit()
            assert client.get(base+paths[0],headers=a).status_code==401
    finally:
        settings.allow_anonymous_local=previous
        app.dependency_overrides.pop(throttle,None)
        app.dependency_overrides.pop(get_db,None)
        engine.dispose()
