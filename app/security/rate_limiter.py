import time

from collections import defaultdict, deque

from fastapi import Request

from starlette.middleware.base import BaseHTTPMiddleware

from starlette.responses import JSONResponse

class InMemoryRateLimitMiddleware(BaseHTTPMiddleware):

    """Simple per-client request limiter for development and assessment."""

    def __init__(

        self,

        app,

        requests_per_minute: int = 60,

    ):

        super().__init__(app)

        self.limit = requests_per_minute

        self.window_seconds = 60

        self.requests = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):

        client = request.client.host if request.client else "unknown"

        key = f"{client}:{request.url.path}"

        now = time.monotonic()

        timestamps = self.requests[key]

        while timestamps and now - timestamps[0] >= self.window_seconds:

            timestamps.popleft()

        if len(timestamps) >= self.limit:

            return JSONResponse(

                status_code=429,

                content={"detail": "Rate limit exceeded"},

                headers={"Retry-After": "60"},

            )

        timestamps.append(now)

        return await call_next(request)