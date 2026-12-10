from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.db.database import Base,get_db
from app.db.models import Account,AccountSession

def test_account_session_lifecycle():
    engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions=sessionmaker(bind=engine)
    def override():
        with sessions() as db:
            yield db
    from app.api.routes.auth import throttle
    app.dependency_overrides[throttle]=lambda:None
    app.dependency_overrides[get_db]=override
    try:
        with TestClient(app) as client:
            base="/api/v1/auth"
            body={"username":"test-user","password":"long-test-password"}
            assert client.post(base+"/register",json=body).status_code==201
            assert client.post(base+"/register",json=body).status_code==409
            assert client.post(base+"/login",json={**body,"password":"incorrect-password"}).status_code==401
            assert client.get(base+"/me").status_code==401
            response=client.post(base+"/login",json=body)
            assert response.status_code==200
            token=response.json()["access_token"]
            headers={"Authorization":"Bearer "+token}
            assert client.get(base+"/me",headers=headers).json()["username"]=="test-user"
            with sessions() as db:
                assert body["password"] not in db.scalar(select(Account)).password_hash
                assert db.scalar(select(AccountSession)).token_hash!=token
            assert client.post(base+"/logout",headers=headers).status_code==200
            assert client.get(base+"/me",headers=headers).status_code==401
    finally:
        app.dependency_overrides.pop(throttle,None)
        app.dependency_overrides.pop(get_db,None)
        engine.dispose()
