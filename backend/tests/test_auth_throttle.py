from unittest.mock import patch,MagicMock
from fastapi.testclient import TestClient
from app.main import app

def test_auth_throttle_fails_closed():
    with TestClient(app) as client:
        body={"username":"rate-test","password":"long-test-password"}
        with patch("app.api.routes.auth.connection",side_effect=OSError):
            assert client.post("/api/v1/auth/login",json=body).status_code==503
        with patch("app.api.routes.auth.connection",return_value=MagicMock()),patch("app.api.routes.auth.admit",return_value=False):
            assert client.post("/api/v1/auth/register",json=body).status_code==429
