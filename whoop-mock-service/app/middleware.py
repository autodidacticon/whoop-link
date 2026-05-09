"""Middleware for WHOOP Mock Service."""

import random
import time
from collections import defaultdict

from fastapi import HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware."""

    def __init__(self, app):
        super().__init__(app)
        self.requests: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        if not settings.rate_limit_enabled:
            return await call_next(request)

        # Use client IP as identifier (in production, use user_id from token)
        client_ip = request.client.host if request.client else "unknown"

        # Clean up old entries
        current_time = time.time()
        self.requests[client_ip] = [
            req_time
            for req_time in self.requests[client_ip]
            if current_time - req_time < 60
        ]

        # Check rate limit
        if len(self.requests[client_ip]) >= settings.rate_limit_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "rate_limit_exceeded",
                    "error_description": f"Rate limit of {settings.rate_limit_per_minute} requests per minute exceeded",
                },
            )

        # Record this request
        self.requests[client_ip].append(current_time)

        return await call_next(request)


class ErrorSimulationMiddleware(BaseHTTPMiddleware):
    """Middleware to simulate random API errors for testing."""

    async def dispatch(self, request: Request, call_next):
        if not settings.error_simulation_enabled:
            return await call_next(request)

        # Skip health check endpoint
        if request.url.path == "/health":
            return await call_next(request)

        # Randomly inject errors based on configured rate
        if random.randint(1, 100) <= settings.error_rate_percent:
            # Randomly choose error type
            error_type = random.choice([401, 500, 503])

            if error_type == 401:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={
                        "error": "invalid_token",
                        "error_description": "Simulated authentication error",
                    },
                )
            elif error_type == 500:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail={
                        "error": "internal_error",
                        "error_description": "Simulated internal server error",
                    },
                )
            else:  # 503
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail={
                        "error": "service_unavailable",
                        "error_description": "Simulated service unavailable error",
                    },
                )

        return await call_next(request)
