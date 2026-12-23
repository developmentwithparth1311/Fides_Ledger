import sqlite3

from fastapi import APIRouter, Request
from pydantic import BaseModel

from vyaparsetu import __version__
from vyaparsetu.core.config import get_settings

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    sqlite_version: str
    request_id: str


@router.get("/health", response_model=HealthResponse, tags=["system"])
@router.get("/api/v1/health", response_model=HealthResponse, tags=["system"])
def health_check(request: Request) -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service="vyaparsetu-backend",
        version=__version__,
        environment=settings.env,
        sqlite_version=sqlite3.sqlite_version,
        request_id=request.state.request_id,
    )
