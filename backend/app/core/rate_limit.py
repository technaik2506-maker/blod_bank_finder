from collections import defaultdict, deque
import threading
import time

from app.core.exceptions import RateLimitExceededError


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window rate limiter for authentication attempts."""

    def __init__(self) -> None:
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check_and_record(
        self, key: str, *, max_attempts: int, window_seconds: int
    ) -> None:
        now = time.monotonic()
        cutoff = now - float(window_seconds)

        with self._lock:
            bucket = self._attempts[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_attempts:
                raise RateLimitExceededError(
                    "Too many login attempts. Please wait a moment before trying again."
                )
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._attempts.clear()


_login_rate_limiter = SlidingWindowRateLimiter()


def get_login_rate_limiter() -> SlidingWindowRateLimiter:
    return _login_rate_limiter
