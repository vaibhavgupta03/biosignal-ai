"""Health and configuration endpoints."""

from fastapi import APIRouter

from ..config import settings
from ..schemas.ecg import HealthResponse

router = APIRouter(tags=["System"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.version,
        disclaimer=settings.disclaimer,
    )


@router.get("/config")
def get_config() -> dict:
    return {
        "app_name": settings.app_name,
        "version": settings.version,
        "max_upload_bytes": settings.max_upload_bytes,
        "dsp_defaults": settings.dsp.model_dump(),
        "disclaimer": settings.disclaimer,
    }
