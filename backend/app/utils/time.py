import logging
from datetime import datetime, timedelta, timezone

from app.core.constants import (
    MAX_FUTURE_CLOCK_SKEW_SECONDS,
    STALENESS_THRESHOLD_HOURS,
)

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    """Return timezone-aware current UTC datetime."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    """Normalize a datetime to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_stock_outdated(
    stock_updated_at: datetime | None,
    reference_now: datetime | None = None,
) -> bool:
    """Evaluate 24-hour staleness and safely reject invalid future timestamps."""
    if stock_updated_at is None:
        return True

    now = ensure_utc(reference_now) if reference_now else utc_now()
    updated = ensure_utc(stock_updated_at)

    # Future timestamps beyond minor clock skew are unsafe to treat as fresh
    if updated > now + timedelta(seconds=MAX_FUTURE_CLOCK_SKEW_SECONDS):
        logger.warning(
            "Encountered future stock timestamp (%s > %s); marking as outdated.",
            updated.isoformat(),
            now.isoformat(),
        )
        return True

    age = now - updated
    return age > timedelta(hours=STALENESS_THRESHOLD_HOURS)
