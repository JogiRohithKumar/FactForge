"""Internal dependency readiness; never expose connection details."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text
from redis import Redis
from app.core.config import get_settings
from app.db.database import engine

router = APIRouter()

@router.get("/ready", include_in_schema=False)
def readiness():
    checks = {"database": False, "redis": False}
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        pass
    try:
        with Redis.from_url(get_settings().redis_url, socket_connect_timeout=2, socket_timeout=2) as client:
            checks["redis"] = bool(client.ping())
    except Exception:
        pass
    ready = all(checks.values())
    return JSONResponse({"status": "ready" if ready else "unavailable", "checks": checks},
                        status_code=200 if ready else 503, headers={"Cache-Control": "no-store"})
