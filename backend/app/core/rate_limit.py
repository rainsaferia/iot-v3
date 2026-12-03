import threading
import time
from collections import defaultdict, deque

from app.core.exceptions import AppError

AUTH_LOGIN_LIMIT: tuple[int, int] = (10, 60)
AI_CHAT_LIMIT: tuple[int, int] = (20, 60)
TELEMETRY_INGEST_LIMIT: tuple[int, int] = (120, 60)


class RateLimiter:
    """Thread-safe in-memory sliding-window rate limiter (SEC-008 §6)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    def check(
        self,
        bucket: str,
        key: str,
        limit: int,
        window_seconds: int = 60,
        now: float | None = None,
    ) -> None:
        current = now if now is not None else time.monotonic()
        cutoff = current - window_seconds
        cache_key = (bucket, key)

        with self._lock:
            dq = self._buckets[cache_key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                raise AppError(
                    code="RATE_LIMITED",
                    message=(
                        f"Rate limit exceeded for '{bucket}' "
                        f"({limit} requests per {window_seconds}s)."
                    ),
                    status_code=429,
                    retryable=True,
                )
            dq.append(current)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


rate_limiter = RateLimiter()
