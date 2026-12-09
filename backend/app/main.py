from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.middleware.security import SecurityHeadersMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the Blood Bank Finder FastAPI application."""
    cfg = settings or get_settings()
    configure_logging(debug=cfg.APP_DEBUG)

    application = FastAPI(
        title=cfg.APP_TITLE,
        version="1.0",
        description=(
            "REST API for locating nearby blood banks with available stock, "
            "managing bank inventory, and administering registered facilities."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )
    application.state.settings = cfg

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
    )
    application.add_middleware(SecurityHeadersMiddleware)

    register_exception_handlers(application)
    application.include_router(api_v1_router, prefix=cfg.API_V1_PREFIX)

    return application


app = create_app()
