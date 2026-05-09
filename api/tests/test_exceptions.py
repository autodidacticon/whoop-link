"""
Tests for custom exception classes and exception handlers.
"""

from unittest.mock import MagicMock

import pytest
from fastapi import Request

from exceptions import (
    APIException,
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    ErrorResponse,
    ExternalServiceError,
    NotFoundError,
    RateLimitError,
    ValidationError,
    ValidationErrorDetail,
    ValidationErrorResponse,
    api_exception_handler,
    general_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)


class TestExceptionClasses:
    """Tests for custom exception hierarchy."""

    def test_api_exception_defaults(self):
        exc = APIException("test error")
        assert exc.message == "test error"
        assert exc.error_code == "api_error"
        assert exc.status_code == 500
        assert exc.details == {}

    def test_api_exception_custom_fields(self):
        exc = APIException("err", error_code="custom", status_code=418, details={"k": "v"})
        assert exc.error_code == "custom"
        assert exc.status_code == 418
        assert exc.details == {"k": "v"}

    def test_authentication_error(self):
        exc = AuthenticationError("bad creds")
        assert exc.status_code == 401
        assert exc.error_code == "authentication_error"
        assert exc.message == "bad creds"

    def test_authentication_error_default_message(self):
        exc = AuthenticationError()
        assert exc.message == "Authentication failed"

    def test_authorization_error(self):
        exc = AuthorizationError("no access")
        assert exc.status_code == 403
        assert exc.error_code == "authorization_error"

    def test_authorization_error_default_message(self):
        exc = AuthorizationError()
        assert exc.message == "Insufficient permissions"

    def test_not_found_error(self):
        exc = NotFoundError("item missing")
        assert exc.status_code == 404
        assert exc.error_code == "not_found"

    def test_conflict_error(self):
        exc = ConflictError("duplicate")
        assert exc.status_code == 409
        assert exc.error_code == "conflict"

    def test_external_service_error(self):
        exc = ExternalServiceError("timeout")
        assert exc.status_code == 502
        assert exc.error_code == "external_service_error"

    def test_rate_limit_error(self):
        exc = RateLimitError("too fast")
        assert exc.status_code == 429
        assert exc.error_code == "rate_limit_exceeded"

    def test_validation_error(self):
        exc = ValidationError("bad input", details={"field": "email"})
        assert exc.status_code == 422
        assert exc.error_code == "validation_error"
        assert exc.details == {"field": "email"}

    def test_exception_str(self):
        exc = APIException("test message")
        assert str(exc) == "test message"


class TestResponseModels:
    """Tests for error response Pydantic models."""

    def test_error_response_serialization(self):
        resp = ErrorResponse(error="test", message="error occurred")
        data = resp.model_dump()
        assert data["error"] == "test"
        assert data["message"] == "error occurred"
        assert "timestamp" in data

    def test_error_response_with_details(self):
        resp = ErrorResponse(error="test", message="err", details={"key": "val"})
        data = resp.model_dump()
        assert data["details"] == {"key": "val"}

    def test_validation_error_detail(self):
        detail = ValidationErrorDetail(field="email", message="invalid", value="bad")
        assert detail.field == "email"
        assert detail.message == "invalid"
        assert detail.value == "bad"

    def test_validation_error_response(self):
        details = [ValidationErrorDetail(field="name", message="required", value=None)]
        resp = ValidationErrorResponse(message="validation failed", details=details)
        data = resp.model_dump()
        assert data["error"] == "validation_error"
        assert len(data["details"]) == 1


class TestExceptionHandlers:
    """Tests for exception handler functions."""

    @pytest.fixture
    def mock_request(self):
        return MagicMock(spec=Request)

    @pytest.mark.asyncio
    async def test_api_exception_handler(self, mock_request):
        exc = NotFoundError("user not found", details={"user_id": 42})
        response = await api_exception_handler(mock_request, exc)
        assert response.status_code == 404
        import json
        body = json.loads(response.body)
        assert body["error"] == "not_found"
        assert body["message"] == "user not found"

    @pytest.mark.asyncio
    async def test_http_exception_handler(self, mock_request):
        from fastapi import HTTPException
        exc = HTTPException(status_code=403, detail="forbidden")
        response = await http_exception_handler(mock_request, exc)
        assert response.status_code == 403
        import json
        body = json.loads(response.body)
        assert body["error"] == "http_error"
        assert body["message"] == "forbidden"

    @pytest.mark.asyncio
    async def test_general_exception_handler(self, mock_request):
        exc = RuntimeError("something broke")
        response = await general_exception_handler(mock_request, exc)
        assert response.status_code == 500
        import json
        body = json.loads(response.body)
        assert body["error"] == "internal_server_error"

    @pytest.mark.asyncio
    async def test_validation_exception_handler_generic(self, mock_request):
        exc = ValueError("bad value")
        response = await validation_exception_handler(mock_request, exc)
        assert response.status_code == 422
        import json
        body = json.loads(response.body)
        assert body["error"] == "validation_error"
        assert "bad value" in body["message"]

    @pytest.mark.asyncio
    async def test_validation_exception_handler_with_errors(self, mock_request):
        """Test handler with Pydantic-style validation errors."""
        exc = MagicMock()
        exc.errors.return_value = [
            {"loc": ("body", "email"), "msg": "invalid email", "input": "not-an-email"}
        ]
        response = await validation_exception_handler(mock_request, exc)
        assert response.status_code == 422
        import json
        body = json.loads(response.body)
        assert body["error"] == "validation_error"
        assert len(body["details"]) == 1
        assert body["details"][0]["field"] == "body.email"
