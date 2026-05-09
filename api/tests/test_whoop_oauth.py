"""
Tests for the WhoopOAuth class in auth.py.

Tests the OAuth flow methods: get_authorization_url, exchange_code_for_token,
refresh_access_token, get_user_info, and rate limiting.
"""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from auth import WhoopOAuth
from exceptions import AuthenticationError


@pytest.fixture
def whoop_oauth():
    """Create a WhoopOAuth instance with test settings."""
    with patch("auth.get_settings") as mock_settings:
        settings = MagicMock()
        settings.whoop_api_mode = "production"
        settings.whoop_api_base_url = "https://api.prod.whoop.com"
        settings.whoop_client_id = "test_client_id"
        settings.whoop_client_secret = "test_client_secret"
        settings.app_name = "test-app"
        settings.app_version = "1.0.0"
        mock_settings.return_value = settings
        oauth = WhoopOAuth()
    return oauth


@pytest.fixture
def mock_whoop_oauth():
    """Create a WhoopOAuth instance in mock mode."""
    with patch("auth.get_settings") as mock_settings:
        settings = MagicMock()
        settings.whoop_api_mode = "mock"
        settings.whoop_mock_url = "http://localhost:8001"
        settings.whoop_client_id = "mock_client_id"
        settings.whoop_client_secret = "mock_client_secret"
        settings.app_name = "test-app"
        settings.app_version = "1.0.0"
        mock_settings.return_value = settings
        oauth = WhoopOAuth()
    return oauth


class TestGetAuthorizationUrl:
    """Tests for WhoopOAuth.get_authorization_url."""

    def test_returns_valid_url(self, whoop_oauth):
        url = whoop_oauth.get_authorization_url("http://localhost:3000/callback")
        assert "client_id=test_client_id" in url
        assert "redirect_uri=http://localhost:3000/callback" in url
        assert "response_type=code" in url
        assert "scope=" in url

    def test_includes_state_parameter(self, whoop_oauth):
        url = whoop_oauth.get_authorization_url(
            "http://localhost:3000/callback", state="csrf_token_123"
        )
        assert "state=csrf_token_123" in url

    def test_no_state_parameter(self, whoop_oauth):
        url = whoop_oauth.get_authorization_url("http://localhost:3000/callback")
        assert "state=" not in url

    def test_invalid_redirect_uri_rejected(self, whoop_oauth):
        with pytest.raises(AuthenticationError, match="Invalid redirect URI"):
            whoop_oauth.get_authorization_url("ftp://evil.com/callback")

    def test_empty_redirect_uri_rejected(self, whoop_oauth):
        with pytest.raises(AuthenticationError, match="Redirect URI is required"):
            whoop_oauth.get_authorization_url("")

    def test_missing_client_id_raises(self):
        with patch("auth.get_settings") as mock_settings:
            settings = MagicMock()
            settings.whoop_api_mode = "production"
            settings.whoop_api_base_url = "https://api.prod.whoop.com"
            settings.whoop_client_id = None
            settings.whoop_client_secret = "secret"
            mock_settings.return_value = settings
            oauth = WhoopOAuth()

        with pytest.raises(AuthenticationError, match="client ID not configured"):
            oauth.get_authorization_url("http://localhost:3000/callback")

    def test_https_redirect_uri_accepted(self, whoop_oauth):
        url = whoop_oauth.get_authorization_url("https://myapp.com/callback")
        assert "redirect_uri=https://myapp.com/callback" in url

    def test_mock_mode_uses_mock_auth_url(self, mock_whoop_oauth):
        url = mock_whoop_oauth.get_authorization_url("http://localhost:3000/callback")
        assert url.startswith("http://localhost:8001/oauth/authorize")


class TestExchangeCodeForToken:
    """Tests for WhoopOAuth.exchange_code_for_token."""

    @pytest.mark.asyncio
    async def test_successful_exchange(self, whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "access_token": "new_token",
            "refresh_token": "new_refresh",
            "expires_in": 3600,
        }

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            result = await whoop_oauth.exchange_code_for_token("auth_code", "http://localhost/callback")

        assert result["access_token"] == "new_token"
        assert result["refresh_token"] == "new_refresh"

    @pytest.mark.asyncio
    async def test_empty_code_rejected(self, whoop_oauth):
        with pytest.raises(AuthenticationError, match="Authorization code is required"):
            await whoop_oauth.exchange_code_for_token("", "http://localhost/callback")

    @pytest.mark.asyncio
    async def test_missing_credentials_rejected(self):
        with patch("auth.get_settings") as mock_settings:
            settings = MagicMock()
            settings.whoop_api_mode = "production"
            settings.whoop_api_base_url = "https://api.prod.whoop.com"
            settings.whoop_client_id = None
            settings.whoop_client_secret = None
            mock_settings.return_value = settings
            oauth = WhoopOAuth()

        with pytest.raises(AuthenticationError, match="credentials not configured"):
            await oauth.exchange_code_for_token("code", "http://localhost/callback")

    @pytest.mark.asyncio
    async def test_400_response_raises(self, whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.headers = {"content-type": "application/json"}
        mock_response.json.return_value = {"error_description": "Bad code"}

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            with pytest.raises(AuthenticationError, match="Token exchange failed"):
                await whoop_oauth.exchange_code_for_token("bad_code", "http://localhost/callback")

    @pytest.mark.asyncio
    async def test_401_response_raises(self, whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 401

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            with pytest.raises(AuthenticationError, match="Invalid OAuth credentials"):
                await whoop_oauth.exchange_code_for_token("code", "http://localhost/callback")

    @pytest.mark.asyncio
    async def test_429_response_raises(self, whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 429

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            with pytest.raises(AuthenticationError, match="Rate limit exceeded"):
                await whoop_oauth.exchange_code_for_token("code", "http://localhost/callback")

    @pytest.mark.asyncio
    async def test_timeout_raises(self, whoop_oauth):
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(side_effect=httpx.TimeoutException("timeout"))
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            with pytest.raises(AuthenticationError, match="timed out"):
                await whoop_oauth.exchange_code_for_token("code", "http://localhost/callback")

    @pytest.mark.asyncio
    async def test_connect_error_raises(self, whoop_oauth):
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(side_effect=httpx.ConnectError("connection refused"))
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            with pytest.raises(AuthenticationError, match="Failed to connect"):
                await whoop_oauth.exchange_code_for_token("code", "http://localhost/callback")

    @pytest.mark.asyncio
    async def test_missing_access_token_in_response(self, whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"token_type": "Bearer"}  # no access_token

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            with pytest.raises(AuthenticationError, match="Invalid token response"):
                await whoop_oauth.exchange_code_for_token("code", "http://localhost/callback")


class TestRefreshAccessToken:
    """Tests for WhoopOAuth.refresh_access_token."""

    @pytest.mark.asyncio
    async def test_successful_refresh(self, whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "access_token": "refreshed_token",
            "refresh_token": "new_refresh",
            "expires_in": 7200,
        }

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            result = await whoop_oauth.refresh_access_token("old_refresh_token")

        assert result["access_token"] == "refreshed_token"

    @pytest.mark.asyncio
    async def test_empty_refresh_token_rejected(self, whoop_oauth):
        with pytest.raises(AuthenticationError, match="Refresh token is required"):
            await whoop_oauth.refresh_access_token("")

    @pytest.mark.asyncio
    async def test_400_response_raises(self, whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.headers = {"content-type": "application/json"}
        mock_response.json.return_value = {"error_description": "Invalid refresh token"}

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            with pytest.raises(AuthenticationError, match="Token refresh failed"):
                await whoop_oauth.refresh_access_token("bad_refresh")

    @pytest.mark.asyncio
    async def test_401_response_raises(self, whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 401

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            with pytest.raises(AuthenticationError, match="Invalid refresh token"):
                await whoop_oauth.refresh_access_token("expired_refresh")


class TestGetUserInfo:
    """Tests for WhoopOAuth.get_user_info."""

    @pytest.mark.asyncio
    async def test_successful_get_user_info_mock_mode(self, mock_whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "user_id": 12345,
            "email": "user@example.com",
            "first_name": "Test",
            "last_name": "User",
        }

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            result = await mock_whoop_oauth.get_user_info("valid_token")

        assert result["user_id"] == 12345
        assert result["email"] == "user@example.com"

    @pytest.mark.asyncio
    async def test_empty_access_token_rejected(self, whoop_oauth):
        with pytest.raises(AuthenticationError, match="Access token is required"):
            await whoop_oauth.get_user_info("")

    @pytest.mark.asyncio
    async def test_401_response_in_mock_mode(self, mock_whoop_oauth):
        mock_response = MagicMock()
        mock_response.status_code = 401

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            with pytest.raises(AuthenticationError, match="Invalid access token"):
                await mock_whoop_oauth.get_user_info("bad_token")


class TestRateLimiting:
    """Tests for rate limiting in WhoopOAuth."""

    def test_rate_limit_not_triggered_initially(self, whoop_oauth):
        assert whoop_oauth._is_rate_limited("test_op", 1000.0) is False

    def test_rate_limit_triggered_within_window(self, whoop_oauth):
        whoop_oauth._update_rate_limit("test_op", 1000.0)
        assert whoop_oauth._is_rate_limited("test_op", 1000.5) is True

    def test_rate_limit_cleared_after_window(self, whoop_oauth):
        whoop_oauth._update_rate_limit("test_op", 1000.0)
        assert whoop_oauth._is_rate_limited("test_op", 1001.5) is False

    @pytest.mark.asyncio
    async def test_exchange_rate_limited(self, whoop_oauth):
        whoop_oauth._update_rate_limit("token_exchange", __import__("time").time())
        with pytest.raises(AuthenticationError, match="Rate limit exceeded"):
            await whoop_oauth.exchange_code_for_token("code", "http://localhost/callback")


class TestMockModeConfiguration:
    """Tests for mock mode configuration."""

    def test_mock_mode_urls(self, mock_whoop_oauth):
        assert mock_whoop_oauth.base_url == "http://localhost:8001"
        assert mock_whoop_oauth.token_url == "http://localhost:8001/oauth/token"
        assert mock_whoop_oauth.auth_url == "http://localhost:8001/oauth/authorize"

    def test_production_mode_urls(self, whoop_oauth):
        assert whoop_oauth.base_url == "https://api.prod.whoop.com"
        assert "oauth2/token" in whoop_oauth.token_url
        assert "oauth2/auth" in whoop_oauth.auth_url
