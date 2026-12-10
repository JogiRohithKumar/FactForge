from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.db.database import Base, get_db
from app.workers.tasks import execute

def test_job_lifecycle():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    def override():
        with sessions() as db:
            yield db
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client, patch("app.api.routes.investigations.execute.delay"):
            case = client.post("/api/v1/investigations", json={"title":"Test"}).json()
            url = "/api/v1/investigations/" + case["id"] + "/jobs"
            body = {"text":"A sufficiently long test statement.", "idempotency_key":"test"}
            first = client.post(url,json=body)
            assert first.status_code == 202
            job = first.json()
            assert client.post(url,json=body).json()["id"] == job["id"]
            assert client.post(url,json={**body,"text":"A different sufficiently long statement."}).status_code == 409
            with patch("app.workers.tasks.SessionLocal", sessions), patch("app.workers.tasks.get_prediction", return_value={"is_fake":False,"confidence":75.0}):
                execute.run(job["id"])
                execute.run(job["id"])
            result = client.get("/api/v1/jobs/"+job["id"]).json()
            assert result["status"] == "succeeded"
            assert result["attempts"] == 1
            assert result["progress"] == 100
    finally:
        app.dependency_overrides.pop(get_db,None)
        engine.dispose()
