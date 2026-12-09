from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_app_settings
from app.core.config import Settings
from app.db.session import check_database_health, get_engine
from app.schemas.common import HealthResponse
from app.utils.time import utc_now

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="API Health Check",
    description="Public endpoint reporting service and database connectivity status without exposing secrets.",
)
def health_check(
    response: Response,
    settings: Settings = Depends(get_app_settings),
) -> HealthResponse:
    if settings.REPOSITORY_BACKEND == "postgresql":
        engine = get_engine(settings)
        db_ok, db_status = check_database_health(engine)
        if not db_ok:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return HealthResponse(
                status="degraded",
                service=settings.APP_TITLE,
                version=settings.APP_VERSION,
                environment=settings.APP_ENV,
                repository="postgresql",
                database=db_status,
                timestamp=utc_now(),
            )
        return HealthResponse(
            status="ok",
            service=settings.APP_TITLE,
            version=settings.APP_VERSION,
            environment=settings.APP_ENV,
            repository="postgresql",
            database=db_status,
            timestamp=utc_now(),
        )

    return HealthResponse(
        status="ok",
        service=settings.APP_TITLE,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        repository="in_memory",
        database="not_configured",
        timestamp=utc_now(),
    )
