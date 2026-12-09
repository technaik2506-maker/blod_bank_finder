from fastapi import APIRouter, Depends

from app.api.deps import get_app_settings
from app.core.config import Settings
from app.schemas.common import HealthResponse
from app.utils.time import utc_now

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="API Health Check",
    description="Public endpoint returning service availability status without exposing secrets.",
)
def health_check(settings: Settings = Depends(get_app_settings)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.APP_TITLE,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        repository="in_memory_phase_03",
        timestamp=utc_now(),
    )
