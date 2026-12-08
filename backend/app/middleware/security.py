import threading
import time
from collections import OrderedDict, deque
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings


class BoundedRateLimiter:
    """Thread-safe sliding-window rate limiter with bounded client key cache."""

    def __init__(self, max_requests: int, window_seconds: int = 60, max_clients: int = 10_000) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_clients = max_clients
        self._lock = threading.Lock()
        self._buckets: OrderedDict[str, deque[float]] = OrderedDict()

    def allow(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                if len(self._buckets) >= self.max_clients:
                    self._buckets.popitem(last=False)
                bucket = deque()
                self._buckets[key] = bucket
            else:
                self._buckets.move_to_end(key)

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
                return False, retry_after

            bucket.append(now)
            return True, 0


class SecurityAndTelemetryMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, rate_limiter: BoundedRateLimiter | None = None) -> None:
        super().__init__(app)
        self.rate_limiter = rate_limiter or BoundedRateLimiter(settings.rate_limit_per_minute)

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id

        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit():
            max_bytes = (
                settings.max_upload_size_mb * 1024 * 1024
                if request.url.path.endswith("/upload") or "upload" in request.url.path
                else settings.max_request_body_bytes
            )
            if int(content_length) > max_bytes:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Request payload exceeds maximum allowed size", "request_id": request_id},
                )

        if request.method != "OPTIONS" and request.url.path not in ("/health", "/ready"):
            client_host = request.client.host if request.client else "unknown"
            allowed, retry_after = self.rate_limiter.allow(client_host)
            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded", "retry_after_seconds": retry_after, "request_id": request_id},
                    headers={"Retry-After": str(retry_after)},
                )

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Cache-Control"] = "no-store"
        return response
