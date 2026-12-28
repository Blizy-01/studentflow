"""Configurable sliding-window rate limiter with trusted-proxy IP resolution."""

import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import Request, status

from app.core.config import get_settings
from app.core.exceptions import AppException


class RateLimitExceededError(AppException):
    """Raised when a client exceeds the configured request rate limit."""

    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="RATE_LIMIT_EXCEEDED",
            message="Too many authentication requests. Please try again later.",
            details={"retry_after_seconds": retry_after},
        )


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter keyed by (scope, client_ip)."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, *, max_requests: int, window_seconds: int) -> None:
        """Record a request or raise RateLimitExceededError if limit is exceeded."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                raise RateLimitExceededError(retry_after=retry_after)
            bucket.append(now)

    def reset(self) -> None:
        """Clear all tracked rate-limit buckets (used in tests)."""
        with self._lock:
            self._buckets.clear()


auth_rate_limiter = SlidingWindowRateLimiter()


def resolve_client_ip(request: Request, trusted_proxies: list[str]) -> str:
    """Resolve client IP, honoring X-Forwarded-For only from configured trusted proxies."""
    peer_ip = request.client.host if request.client else "unknown"
    if trusted_proxies and (peer_ip in trusted_proxies or "*" in trusted_proxies):
        xff = request.headers.get("x-forwarded-for")
        if xff:
            # Walk right-to-left skipping trusted proxies to find the originating client IP
            parts = [p.strip() for p in xff.split(",") if p.strip()]
            for ip in reversed(parts):
                if ip not in trusted_proxies:
                    return ip
            if parts:
                return parts[0]
    return peer_ip


def enforce_auth_rate_limit(scope: str):
    """FastAPI dependency factory enforcing per-IP rate limits on auth endpoints."""

    async def _dependency(request: Request) -> None:
        settings = get_settings()
        if not settings.RATE_LIMIT_ENABLED:
            return
        client_ip = resolve_client_ip(request, settings.TRUSTED_PROXIES)
        auth_rate_limiter.check(
            f"{scope}:{client_ip}",
            max_requests=settings.AUTH_RATE_LIMIT_REQUESTS,
            window_seconds=settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
        )

    return _dependency
