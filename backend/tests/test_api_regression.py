from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.database import Base, get_db
from app.services.ml_service import ModelUnavailableError


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    def override():
        with sessions() as db:
            yield db
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def test_prediction_and_history(client):
    with patch("app.api.routes.predict.get_prediction", return_value={
        "is_fake": False, "confidence": 75.0
    }):
        response = client.post("/predict", json={"text": "A sufficiently long example statement."})
    assert response.status_code == 200
    record = response.json()
    assert record["is_fake"] is False
    history = client.get("/history").json()["items"]
    assert history[0]["id"] == record["id"]


def test_invalid_input(client):
    assert client.post("/predict", json={"text": "short"}).status_code == 422
    assert client.get("/history?limit=101").status_code == 422


def test_unavailable_model(client):
    with patch("app.api.routes.predict.get_prediction", side_effect=ModelUnavailableError("missing")):
        assert client.post("/predict", json={"text": "A sufficiently long example statement."}).status_code == 503


def test_unsafe_url(client):
    assert client.post("/predict-url", json={"url": "http://127.0.0.1"}).status_code == 400
