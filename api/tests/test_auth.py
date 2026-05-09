"""
Tests for auth.py: password hashing, JWT tokens, auth dependency functions,
and the _request_with_retry helper on WhoopOAuth.

These tests do NOT require testcontainers — they mock the database layer.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from auth import (
    create_access_token,
    create_refresh_token,
    get_current_active_user,
    get_current_user,
    get_optional_current_user,
    get_password_hash,
    is_admin,
    require_whoop_connection,
    verify_password,
    verify_token,
    WhoopOAuth,
)
from exceptions import AuthenticationError, AuthorizationError


# ------------------------------------------------------------------ #
# Password hashing
# ------------------------------------------------------------------ #

class TestPasswordHashing:
    """Tests for verify_password and get_password_hash."""

    def test_hash_and_verify_success(self):
        password = "my_secure_password"
        hashed = get_password_hash(password)
        assert verify_password(password, hashed) is True

    def test_hash_and_verify_wrong_password(self):
        hashed = get_password_hash("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_hash_is_not_plaintext(self):
        password = "plaintext"
        hashed = get_password_hash(password)
        assert hashed != password

    def test_different_hashes_for_same_password(self):
        """bcrypt produces different hashes for the same password (different salts)."""
        h1 = get_password_hash("same")
        h2 = get_password_hash("same")
        assert h1 != h2
        # Both should still verify
        assert verify_password("same", h1)
        assert verify_password("same", h2)


# ------------------------------------------------------------------ #
# get_current_user (dependency function)
# ------------------------------------------------------------------ #

class TestGetCurrentUser:
    """Tests for the get_current_user dependency."""

    def test_missing_credentials_raises_401(self):
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials=None)
        assert exc_info.value.status_code == 401
        assert "Not authenticated" in exc_info.value.detail

    def test_invalid_jwt_raises_401(self):
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="garbage.token")
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials=creds)
        assert exc_info.value.status_code == 401

    def test_valid_token_user_not_found_raises_401(self):
        token = create_access_token({"sub": "999999"})
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

        mock_db = MagicMock()
        mock_db.exec.return_value.first.return_value = None

        with patch("auth.get_db_session", return_value=mock_db):
            with pytest.raises(HTTPException) as exc_info:
                get_current_user(credentials=creds)
            assert exc_info.value.status_code == 401

    def test_valid_token_returns_user(self):
        token = create_access_token({"sub": "42"})
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

        mock_user = MagicMock()
        mock_user.id = 42
        mock_db = MagicMock()
        mock_db.exec.return_value.first.return_value = mock_user

        with patch("auth.get_db_session", return_value=mock_db):
            user = get_current_user(credentials=creds)
        assert user.id == 42

    def test_token_missing_sub_raises_401(self):
        """Token with no 'sub' claim should raise 401."""
        token = create_access_token({"data": "no_sub"})
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

        mock_db = MagicMock()
        mock_db.exec.return_value.first.return_value = None

        with patch("auth.get_db_session", return_value=mock_db):
            with pytest.raises(HTTPException) as exc_info:
                get_current_user(credentials=creds)
            assert exc_info.value.status_code == 401

    def test_expired_token_raises_401(self):
        token = create_access_token({"sub": "42"}, expires_delta=timedelta(seconds=-1))
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials=creds)
        assert exc_info.value.status_code == 401


# ------------------------------------------------------------------ #
# get_current_active_user
# ------------------------------------------------------------------ #

class TestGetCurrentActiveUser:
    """Tests for get_current_active_user."""

    def test_connected_user_passes(self):
        mock_user = MagicMock()
        mock_user.whoop_connected = True
        result = get_current_active_user(current_user=mock_user)
        assert result is mock_user

    def test_disconnected_user_raises(self):
        mock_user = MagicMock()
        mock_user.whoop_connected = False
        with pytest.raises(AuthorizationError, match="not connected"):
            get_current_active_user(current_user=mock_user)


# ------------------------------------------------------------------ #
# require_whoop_connection
# ------------------------------------------------------------------ #

class TestRequireWhoopConnection:
    """Tests for require_whoop_connection."""

    def test_connected_user_passes(self):
        mock_user = MagicMock()
        mock_user.whoop_connected = True
        result = require_whoop_connection(current_user=mock_user)
        assert result is mock_user

    def test_disconnected_user_raises(self):
        mock_user = MagicMock()
        mock_user.whoop_connected = False
        with pytest.raises(AuthorizationError, match="connection required"):
            require_whoop_connection(current_user=mock_user)


# ------------------------------------------------------------------ #
# get_optional_current_user
# ------------------------------------------------------------------ #

class TestGetOptionalCurrentUser:
    """Tests for get_optional_current_user."""

    def test_no_credentials_returns_none(self):
        result = get_optional_current_user(credentials=None)
        assert result is None

    def test_invalid_credentials_returns_none(self):
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad.token")
        result = get_optional_current_user(credentials=creds)
        assert result is None

    def test_valid_credentials_returns_user(self):
        token = create_access_token({"sub": "42"})
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

        mock_user = MagicMock()
        mock_user.id = 42
        mock_db = MagicMock()
        mock_db.exec.return_value.first.return_value = mock_user

        with patch("auth.get_db_session", return_value=mock_db):
            user = get_optional_current_user(credentials=creds)
        assert user.id == 42


# ------------------------------------------------------------------ #
# is_admin
# ------------------------------------------------------------------ #

class TestIsAdmin:
    """Tests for is_admin."""

    def test_admin_user_passes(self):
        mock_user = MagicMock()
        mock_user.id = 1  # default admin_id

        with patch("auth.get_settings") as mock_settings:
            settings = MagicMock()
            settings.admin_id = 1
            mock_settings.return_value = settings
            result = is_admin(current_user=mock_user)

        assert result is mock_user

    def test_non_admin_raises_403(self):
        mock_user = MagicMock()
        mock_user.id = 42

        with patch("auth.get_settings") as mock_settings:
            settings = MagicMock()
            settings.admin_id = 1
            mock_settings.return_value = settings

            with pytest.raises(HTTPException) as exc_info:
                is_admin(current_user=mock_user)
            assert exc_info.value.status_code == 403
            assert "Admin access required" in exc_info.value.detail


# ------------------------------------------------------------------ #
# WhoopOAuth._request_with_retry
# ------------------------------------------------------------------ #

class TestRequestWithRetry:
    """Tests for WhoopOAuth._request_with_retry method."""

    @pytest.fixture
    def whoop_oauth(self):
        with patch("auth.get_settings") as mock_settings:
            settings = MagicMock()
            settings.whoop_api_mode = "production"
            settings.whoop_api_base_url = "https://api.prod.whoop.com"
            settings.whoop_client_id = "test_id"
            settings.whoop_client_secret = "test_secret"
            settings.app_name = "test"
            settings.app_version = "1.0"
            mock_settings.return_value = settings
            oauth = WhoopOAuth()
        # Speed up retries for testing
        oauth.MAX_RETRIES = 2
        oauth.RETRY_BASE_DELAY = 0.01
        oauth.RETRY_MAX_DELAY = 0.05
        return oauth

    @pytest.mark.asyncio
    async def test_successful_request_no_retry(self, whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 200

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_cls.return_value = mock_client

            result = await whoop_oauth._request_with_retry("get", "https://example.com")

        assert result.status_code == 200

    @pytest.mark.asyncio
    async def test_retries_on_429(self, whoop_oauth):
        rate_limited_response = MagicMock()
        rate_limited_response.status_code = 429
        rate_limited_response.headers = {}

        success_response = MagicMock()
        success_response.status_code = 200

        call_count = 0

        async def mock_get(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                return rate_limited_response
            return success_response

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = mock_get
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_cls.return_value = mock_client

            result = await whoop_oauth._request_with_retry("get", "https://example.com")

        assert result.status_code == 200
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_retries_on_500(self, whoop_oauth):
        error_response = MagicMock()
        error_response.status_code = 500
        error_response.headers = {}

        success_response = MagicMock()
        success_response.status_code = 200

        responses = [error_response, success_response]
        call_idx = 0

        async def mock_get(*args, **kwargs):
            nonlocal call_idx
            resp = responses[min(call_idx, len(responses) - 1)]
            call_idx += 1
            return resp

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = mock_get
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_cls.return_value = mock_client

            result = await whoop_oauth._request_with_retry("get", "https://example.com")

        assert result.status_code == 200

    @pytest.mark.asyncio
    async def test_exhausted_retries_returns_last_response(self, whoop_oauth):
        error_response = MagicMock()
        error_response.status_code = 429
        error_response.headers = {}

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=error_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_cls.return_value = mock_client

            result = await whoop_oauth._request_with_retry("get", "https://example.com")

        # After exhausting retries, the last response is returned
        assert result.status_code == 429

    @pytest.mark.asyncio
    async def test_respects_retry_after_header(self, whoop_oauth):
        rate_limited = MagicMock()
        rate_limited.status_code = 429
        rate_limited.headers = {"Retry-After": "0.01"}

        success = MagicMock()
        success.status_code = 200

        responses = iter([rate_limited, success])

        async def mock_get(*args, **kwargs):
            return next(responses)

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = mock_get
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_cls.return_value = mock_client

            result = await whoop_oauth._request_with_retry("get", "https://example.com")

        assert result.status_code == 200

    @pytest.mark.asyncio
    async def test_retries_on_connection_error(self, whoop_oauth):
        import httpx

        success_response = MagicMock()
        success_response.status_code = 200

        call_count = 0

        async def mock_get(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise httpx.ConnectError("connection refused")
            return success_response

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = mock_get
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_cls.return_value = mock_client

            result = await whoop_oauth._request_with_retry("get", "https://example.com")

        assert result.status_code == 200
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_connection_error_exhausts_retries(self, whoop_oauth):
        import httpx

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(side_effect=httpx.ConnectError("refused"))
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_cls.return_value = mock_client

            with pytest.raises(httpx.ConnectError):
                await whoop_oauth._request_with_retry("get", "https://example.com")

    @pytest.mark.asyncio
    async def test_non_retryable_status_returned_immediately(self, whoop_oauth):
        """4xx errors other than 429 should not be retried."""
        bad_request = MagicMock()
        bad_request.status_code = 400
        bad_request.headers = {}

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=bad_request)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_cls.return_value = mock_client

            result = await whoop_oauth._request_with_retry("post", "https://example.com")

        assert result.status_code == 400
        # Should have been called only once (no retry)
        mock_client.post.assert_called_once()
