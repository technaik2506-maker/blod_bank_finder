import logging
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


def build_engine(settings: Settings) -> Engine:
    """Create a configured SQLAlchemy engine from environment settings."""
    try:
        url = make_url(settings.DATABASE_URL)
    except Exception as exc:
        raise ValueError(f"Invalid DATABASE_URL configuration: {exc}") from exc

    kwargs: dict = {
        "echo": settings.DATABASE_ECHO,
        "future": True,
    }

    if url.get_backend_name() == "sqlite":
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_size"] = settings.DATABASE_POOL_SIZE
        kwargs["max_overflow"] = settings.DATABASE_MAX_OVERFLOW
        kwargs["pool_pre_ping"] = True
        kwargs["pool_recycle"] = 300

    return create_engine(settings.DATABASE_URL, **kwargs)


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a session factory bound to the given engine."""
    return sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


_engine_cache: dict[str, tuple[Engine, sessionmaker[Session]]] = {}


def get_session_factory(settings: Settings | None = None) -> sessionmaker[Session]:
    """Return a cached sessionmaker keyed by database settings."""
    cfg = settings or get_settings()
    cache_key = (
        f"{cfg.DATABASE_URL}|{cfg.DATABASE_ECHO}|"
        f"{cfg.DATABASE_POOL_SIZE}|{cfg.DATABASE_MAX_OVERFLOW}"
    )
    if cache_key not in _engine_cache:
        engine = build_engine(cfg)
        _engine_cache[cache_key] = (engine, build_session_factory(engine))
    return _engine_cache[cache_key][1]


def get_engine(settings: Settings | None = None) -> Engine:
    """Return the configured SQLAlchemy Engine."""
    cfg = settings or get_settings()
    get_session_factory(cfg)
    cache_key = (
        f"{cfg.DATABASE_URL}|{cfg.DATABASE_ECHO}|"
        f"{cfg.DATABASE_POOL_SIZE}|{cfg.DATABASE_MAX_OVERFLOW}"
    )
    return _engine_cache[cache_key][0]


def get_db_session() -> Generator[Session, None, None]:
    """FastAPI dependency yielding an isolated per-request database session."""
    factory = get_session_factory()
    session = factory()
    try:
        yield session
    finally:
        session.close()


def check_database_health(engine: Engine) -> tuple[bool, str]:
    """Execute a lightweight connectivity probe against the configured database."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "connected"
    except SQLAlchemyError as exc:
        logger.warning("Database health check failed: %s", type(exc).__name__)
        return False, "disconnected"
    except Exception as exc:
        logger.warning("Unexpected database health check error: %s", type(exc).__name__)
        return False, "disconnected"
