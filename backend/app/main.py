from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import history, predict, investigations, documents
from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.db.database import init_db
from app.schemas.prediction import HealthResponse
from app.services.ml_service import registry

configure_logging()
settings = get_settings()

@asynccontextmanager
async def lifespan(app):
    if settings.is_production:
        raise RuntimeError("Public deployment blocked until resource authorization is enforced")
    init_db()
    yield

app = FastAPI(
    lifespan=lifespan,
    title=settings.app_name,
    description="Fake-news / misinformation detection API",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/", tags=["meta"])
async def root():
    return {"message": f"{settings.app_name} is running"}


@app.get("/health", response_model=HealthResponse, tags=["meta"])
async def health():
    return {"status": "ok", "model_loaded": registry.is_loaded}


app.include_router(predict.router)
app.include_router(history.router)

app.include_router(investigations.router)

app.include_router(documents.router)

from app.api.routes import evidence
app.include_router(evidence.router)

from app.api.routes import auth
app.include_router(auth.router)

from app.api.routes import operations
app.include_router(operations.router)
