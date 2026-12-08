from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.db.database import Base,get_db

def test_document_ingestion():
    engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions=sessionmaker(bind=engine)
    def override():
        with sessions() as db:
            yield db
    app.dependency_overrides[get_db]=override
    try:
        with TestClient(app) as client:
            case=client.post("/api/v1/investigations",json={"title":"Document test"}).json()
            response=client.post("/api/v1/investigations/"+case["id"]+"/documents/text",json={"text":"The population increased in 2020."})
            assert response.status_code==201
            doc=client.get("/api/v1/documents/"+response.json()["id"]).json()
            assert len(doc["claims"])==1
            assert doc["chunks"][0]["locator"]=="line:1"
    finally:
        app.dependency_overrides.pop(get_db,None)
        engine.dispose()
