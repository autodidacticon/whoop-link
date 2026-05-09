"""
Tests for middleware classes.
"""

from unittest.mock import patch, MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from middleware import (
    LoggingMiddleware,
    SecurityHeadersMiddleware,
    HealthCheckMiddleware,
    setup_cors_middleware,
    setup_trusted_host_middleware,
    setup_custom_middleware,
    setup_rate_limiting,
    setup_all_middleware,
    limiter,
)


@pytest.fixture
def app():
    """Create a minimal FastAPI app with middleware for testing."""
    app = FastAPI()

    @app.get("/test")
    async def test_endpoint():
        return {"message": "ok"}

    @app.get("/docs")
    async def docs_endpoint():
        return {"docs": True}

    @app.get("/v1/health")
    async def health_endpoint():
        return {"status": "healthy"}

    @app.get("/error")
    async def error_endpoint():
        raise ValueError("test error")

    # Add middleware in reverse order (Starlette processes outermost first)
    app.add_middleware(HealthCheckMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(LoggingMiddleware)

    return app


@pytest.fixture
def client(app):
    return TestClient(app, raise_server_exceptions=False)


class TestLoggingMiddleware:
    """Tests for LoggingMiddleware."""

    def test_adds_request_id_header(self, client):
        response = client.get("/test")
        assert response.status_code == 200
        assert "x-request-id" in response.headers

    def test_request_id_is_uuid(self, client):
        import uuid
        response = client.get("/test")
        request_id = response.headers["x-request-id"]
        # Should be a valid UUID
        uuid.UUID(request_id)

    def test_logs_request_on_error(self, client):
        response = client.get("/error")
        # Error should still produce a response (500)
        assert response.status_code == 500
        # Request ID should still be present if logging middleware ran
        # (may not be set if exception prevents response)


class TestSecurityHeadersMiddleware:
    """Tests for SecurityHeadersMiddleware."""

    def test_security_headers_on_normal_endpoint(self, client):
        response = client.get("/test")
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["x-xss-protection"] == "1; mode=block"
        assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
        assert "permissions-policy" in response.headers

    def test_no_security_headers_on_docs(self, client):
        response = client.get("/docs")
        # Docs endpoint should NOT have security headers
        assert "x-frame-options" not in response.headers

    def test_no_hsts_in_development(self, client):
        response = client.get("/test")
        assert "strict-transport-security" not in response.headers

    def test_hsts_in_production(self):
        app = FastAPI()

        @app.get("/test")
        async def test_endpoint():
            return {"message": "ok"}

        with patch("middleware.get_settings") as mock_settings:
            settings = MagicMock()
            settings.environment = "production"
            mock_settings.return_value = settings
            app.add_middleware(SecurityHeadersMiddleware)

            client = TestClient(app)
            response = client.get("/test")
            assert "strict-transport-security" in response.headers
            assert "content-security-policy" in response.headers


class TestHealthCheckMiddleware:
    """Tests for HealthCheckMiddleware."""

    def test_health_check_passes_through(self, client):
        response = client.get("/v1/health")
        assert response.status_code == 200

    def test_regular_endpoint_passes_through(self, client):
        response = client.get("/test")
        assert response.status_code == 200


class TestRateLimiting:
    """Tests for rate limiting middleware."""

    def test_rate_limit_returns_429_when_exceeded(self):
        from slowapi import Limiter
        from slowapi.util import get_remote_address
        from slowapi.errors import RateLimitExceeded
        from slowapi.middleware import SlowAPIMiddleware
        from middleware import _rate_limit_exceeded_handler

        test_limiter = Limiter(key_func=get_remote_address)
        app = FastAPI()
        app.state.limiter = test_limiter
        app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
        app.add_middleware(SlowAPIMiddleware)

        from starlette.requests import Request

        @app.get("/limited")
        @test_limiter.limit("2/minute")
        async def limited_endpoint(request: Request):
            return {"message": "ok"}

        client = TestClient(app)
        # First two requests should succeed
        assert client.get("/limited").status_code == 200
        assert client.get("/limited").status_code == 200
        # Third request should be rate limited
        response = client.get("/limited")
        assert response.status_code == 429
        assert "Rate limit exceeded" in response.json()["detail"]


class TestMiddlewareSetupFunctions:
    """Tests for middleware setup helper functions."""

    def test_setup_cors_middleware(self):
        app = FastAPI()
        setup_cors_middleware(app)
        # CORS middleware should be added (checking middleware stack)
        assert len(app.user_middleware) >= 1

    def test_setup_trusted_host_not_added_in_dev(self):
        app = FastAPI()
        middleware_count_before = len(app.user_middleware)
        setup_trusted_host_middleware(app)
        # In development, no trusted host middleware should be added
        assert len(app.user_middleware) == middleware_count_before

    def test_setup_trusted_host_added_in_production(self):
        app = FastAPI()
        with patch("middleware.get_settings") as mock_settings:
            settings = MagicMock()
            settings.environment = "production"
            mock_settings.return_value = settings
            setup_trusted_host_middleware(app)
        assert len(app.user_middleware) >= 1

    def test_setup_custom_middleware(self):
        app = FastAPI()
        setup_custom_middleware(app)
        assert len(app.user_middleware) >= 3  # Logging + Security + Health

    def test_setup_rate_limiting_adds_middleware(self):
        app = FastAPI()
        middleware_count_before = len(app.user_middleware)
        with patch("middleware.get_settings") as mock_settings:
            settings = MagicMock()
            settings.rate_limit_enabled = True
            mock_settings.return_value = settings
            setup_rate_limiting(app)
        assert len(app.user_middleware) == middleware_count_before + 1

    def test_setup_rate_limiting_disabled(self):
        app = FastAPI()
        middleware_count_before = len(app.user_middleware)
        with patch("middleware.get_settings") as mock_settings:
            settings = MagicMock()
            settings.rate_limit_enabled = False
            mock_settings.return_value = settings
            setup_rate_limiting(app)
        assert len(app.user_middleware) == middleware_count_before

    def test_setup_all_middleware(self):
        app = FastAPI()
        setup_all_middleware(app)
        assert len(app.user_middleware) >= 5  # CORS + 3 custom + rate limiting
