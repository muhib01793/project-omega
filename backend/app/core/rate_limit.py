"""Sliding-window rate limiting middleware (in-memory for MVP, Redis-ready)."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings


class InMemoryRateLimiter:
    """Thread-safe sliding-window per-key rate limiter."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self.total_limited = 0

    def allow(self, key: str, limit: int, window_seconds: float = 60.0) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                self.total_limited += 1
                retry_after = max(1, int(window_seconds - (now - dq[0])))
                return False, retry_after
            dq.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()
            self.total_limited = 0


rate_limiter = InMemoryRateLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Applies basic per-client IP rate limiting to API endpoints."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        settings = get_settings()
        path = request.url.path
        if settings.app_env.lower() == "test" or path.endswith("/health"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        limit = max(20, settings.rate_limit_requests_per_minute)
        # Tighter limit on auth endpoints to deter credential stuffing
        if "/auth/login" in path or "/auth/register" in path:
            limit = min(limit, 30)
            key = f"auth:{client_ip}"
        else:
            key = f"api:{client_ip}"

        allowed, retry_after = rate_limiter.allow(key, limit=limit, window_seconds=60.0)
        if not allowed:
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(retry_after)},
                content={
                    "error": {
                        "code": "rate_limited",
                        "message": f"Too many requests. Retry after {retry_after} seconds.",
                        "request_id": getattr(request.state, "request_id", ""),
                    }
                },
            )
        return await call_next(request)
