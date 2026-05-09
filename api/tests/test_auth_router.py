"""
Test suite for the authentication router endpoints.

This test suite:
1. Sets up a SQLite in-memory database
2. Creates database tables via SQLModel metadata
3. Tests all auth router endpoints with proper mocking of WHOOP OAuth
4. Validates token exchange, refresh, logout, and profile flows
5. Tests edge cases: expired tokens, invalid tokens, missing tokens
"""

import random
from datetime import datetime, timedelta, timezone
from typing import Dict
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, select

from auth import create_access_token, create_refresh_token, verify_token
from db.models import User
from main import create_app


# --- Mock WHOOP OAuth responses ---

MOCK_WHOOP_TOKEN_RESPONSE = {
    "access_token": "whoop_access_token_123",
    "refresh_token": "whoop_refresh_token_456",
    "expires_in": 3600,
    "token_type": "Bearer",
}

MOCK_WHOOP_USER_INFO = {
    "id": 99001,
    "email": "testuser@example.com",
    "username": "test_whoop_user",
    "first_name": "Test",
    "last_name": "User",
}


def _unique_id():
    """Generate a unique numeric ID for test isolation."""
    return random.randint(100000, 999999)


class TestAuthRouter:
    """Test class for the authentication router endpoints."""

    @pytest.fixture(scope="class")
    def engine(self, sqlite_engine):
        """Use the shared SQLite engine (tables already created)."""
        return sqlite_engine

    @pytest.fixture(scope="class")
    def app(self, engine):
        """Create FastAPI app with test database."""
        import database

        original_engine = database.engine
        original_session_local = database.SessionLocal

        database.engine = engine
        database.SessionLocal = sessionmaker(
            bind=engine, class_=Session, autocommit=False, autoflush=False
        )

        try:
            app = create_app()
            yield app
        finally:
            database.engine = original_engine
            database.SessionLocal = original_session_local

    @pytest.fixture(scope="class")
    def client(self, app):
        """Create test client."""
        return TestClient(app)

    @pytest.fixture()
    def db_session(self, engine):
        """Create a fresh database session for per-test use."""
        with Session(engine) as session:
            yield session

    @pytest.fixture()
    def test_user(self, db_session) -> User:
        """Create and persist a test user with WHOOP connected."""
        uid = _unique_id()
        user = User(
            username=f"alice_auth_{uid}",
            email=f"alice_auth_{uid}@example.com",
            whoop_user_id=str(uid),
            whoop_access_token="existing_whoop_token",
            whoop_refresh_token="existing_whoop_refresh",
            whoop_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            whoop_connected=True,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    @pytest.fixture()
    def test_user_expired_whoop(self, db_session) -> User:
        """Create a user whose WHOOP token is expired."""
        uid = _unique_id()
        user = User(
            username=f"expired_whoop_{uid}",
            email=f"expired_whoop_{uid}@example.com",
            whoop_user_id=str(uid),
            whoop_access_token="expired_whoop_token",
            whoop_refresh_token="expired_whoop_refresh",
            whoop_token_expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
            whoop_connected=True,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    @pytest.fixture()
    def test_user_disconnected(self, db_session) -> User:
        """Create a user with WHOOP disconnected."""
        uid = _unique_id()
        user = User(
            username=f"disconnected_{uid}",
            email=f"disconnected_{uid}@example.com",
            whoop_user_id=None,
            whoop_access_token=None,
            whoop_refresh_token=None,
            whoop_token_expires_at=None,
            whoop_connected=False,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    def _auth_headers(self, user_id: int) -> Dict[str, str]:
        """Create JWT Authorization header for a user."""
        token = create_access_token({"sub": str(user_id)})
        return {"Authorization": f"Bearer {token}"}

    # ------------------------------------------------------------------ #
    # GET /v1/auth/whoop/authorize
    # ------------------------------------------------------------------ #

    def test_initiate_whoop_auth_redirect(self, client):
        """Test initiating WHOOP OAuth returns a redirect with auth URL."""
        response = client.get(
            "/v1/auth/whoop/authorize",
            params={"redirect_uri": "http://localhost:3000/callback"},
            follow_redirects=False,
        )
        assert response.status_code == 302
        assert "location" in response.headers
        location = response.headers["location"]
        assert "client_id" in location
        assert "redirect_uri" in location

    def test_initiate_whoop_auth_with_state(self, client):
        """Test that optional state parameter is forwarded in the redirect URL."""
        response = client.get(
            "/v1/auth/whoop/authorize",
            params={
                "redirect_uri": "http://localhost:3000/callback",
                "state": "random_csrf_state",
            },
            follow_redirects=False,
        )
        assert response.status_code == 302
        assert "random_csrf_state" in response.headers["location"]

    def test_initiate_whoop_auth_invalid_redirect_uri(self, client):
        """Test that an invalid redirect_uri is rejected."""
        response = client.get(
            "/v1/auth/whoop/authorize",
            params={"redirect_uri": "ftp://evil.com/callback"},
        )
        assert response.status_code == 400
        assert "Invalid redirect URI" in response.json()["detail"]

    def test_initiate_whoop_auth_missing_redirect_uri(self, client):
        """Test that missing redirect_uri returns 422."""
        response = client.get("/v1/auth/whoop/authorize")
        assert response.status_code == 422

    # ------------------------------------------------------------------ #
    # GET /v1/auth/whoop/callback  (token exchange)
    # ------------------------------------------------------------------ #

    @patch("routers.whoop_auth.whoop_oauth")
    def test_callback_new_user(self, mock_oauth, client):
        """Test OAuth callback creates a new user and returns JWT tokens."""
        uid = _unique_id()
        mock_oauth.exchange_code_for_token = AsyncMock(return_value=MOCK_WHOOP_TOKEN_RESPONSE)
        mock_oauth.get_user_info = AsyncMock(return_value={
            **MOCK_WHOOP_USER_INFO,
            "id": uid,
            "email": f"newuser_{uid}@example.com",
            "username": f"new_whoop_{uid}",
        })

        response = client.get(
            "/v1/auth/whoop/callback",
            params={"code": "auth_code_abc"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["expires_in"] == 3600
        assert data["user"]["email"] == f"newuser_{uid}@example.com"
        assert data["user"]["whoop_connected"] is True

    @patch("routers.whoop_auth.whoop_oauth")
    def test_callback_existing_user(self, mock_oauth, client, test_user):
        """Test OAuth callback updates an existing user's tokens."""
        mock_oauth.exchange_code_for_token = AsyncMock(return_value=MOCK_WHOOP_TOKEN_RESPONSE)
        user_info = {**MOCK_WHOOP_USER_INFO, "id": int(test_user.whoop_user_id)}
        mock_oauth.get_user_info = AsyncMock(return_value=user_info)

        response = client.get(
            "/v1/auth/whoop/callback",
            params={"code": "auth_code_existing"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["user"]["id"] == test_user.id
        assert data["user"]["whoop_connected"] is True

    @patch("routers.whoop_auth.whoop_oauth")
    def test_callback_no_email(self, mock_oauth, client):
        """Test OAuth callback rejects when WHOOP provides no email."""
        mock_oauth.exchange_code_for_token = AsyncMock(return_value=MOCK_WHOOP_TOKEN_RESPONSE)
        mock_oauth.get_user_info = AsyncMock(return_value={"id": 99999, "email": ""})

        response = client.get(
            "/v1/auth/whoop/callback",
            params={"code": "auth_code_no_email"},
        )

        assert response.status_code == 400
        assert "Email not provided" in response.json()["detail"]

    @patch("routers.whoop_auth.whoop_oauth")
    def test_callback_token_exchange_failure(self, mock_oauth, client):
        """Test OAuth callback handles token exchange failure."""
        from exceptions import AuthenticationError
        mock_oauth.exchange_code_for_token = AsyncMock(
            side_effect=AuthenticationError("Token exchange failed: Invalid authorization code")
        )

        response = client.get(
            "/v1/auth/whoop/callback",
            params={"code": "bad_code"},
        )

        assert response.status_code == 401

    @patch("routers.whoop_auth.whoop_oauth")
    def test_callback_user_info_failure(self, mock_oauth, client):
        """Test OAuth callback handles user info fetch failure."""
        mock_oauth.exchange_code_for_token = AsyncMock(return_value=MOCK_WHOOP_TOKEN_RESPONSE)
        mock_oauth.get_user_info = AsyncMock(side_effect=Exception("WHOOP API unreachable"))

        response = client.get(
            "/v1/auth/whoop/callback",
            params={"code": "auth_code_xyz"},
        )

        assert response.status_code == 500
        assert "Failed to handle OAuth callback" in response.json()["detail"]

    def test_callback_missing_code(self, client):
        """Test OAuth callback rejects request without code parameter."""
        response = client.get("/v1/auth/whoop/callback")
        assert response.status_code == 422

    # ------------------------------------------------------------------ #
    # POST /v1/auth/refresh
    # ------------------------------------------------------------------ #

    def test_refresh_token_success(self, client, test_user):
        """Test successful token refresh returns new JWT tokens."""
        refresh = create_refresh_token({"sub": str(test_user.id)})

        response = client.post(
            "/v1/auth/refresh",
            json={"refresh_token": refresh},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["user"]["id"] == test_user.id

    @patch("routers.whoop_auth.whoop_oauth")
    def test_refresh_token_triggers_whoop_refresh_when_expiring(
        self, mock_oauth, client, test_user_expired_whoop
    ):
        """Test that refresh also refreshes WHOOP tokens when they are about to expire."""
        mock_oauth.refresh_access_token = AsyncMock(
            return_value={
                "access_token": "new_whoop_access",
                "refresh_token": "new_whoop_refresh",
                "expires_in": 7200,
            }
        )

        refresh = create_refresh_token({"sub": str(test_user_expired_whoop.id)})

        response = client.post(
            "/v1/auth/refresh",
            json={"refresh_token": refresh},
        )

        assert response.status_code == 200
        mock_oauth.refresh_access_token.assert_called_once()

    @patch("routers.whoop_auth.whoop_oauth")
    def test_refresh_token_whoop_refresh_failure_disconnects(
        self, mock_oauth, client, test_user_expired_whoop
    ):
        """Test that a failed WHOOP refresh disconnects the user but still returns JWT."""
        from exceptions import AuthenticationError
        mock_oauth.refresh_access_token = AsyncMock(
            side_effect=AuthenticationError("Invalid refresh token")
        )

        refresh = create_refresh_token({"sub": str(test_user_expired_whoop.id)})

        response = client.post(
            "/v1/auth/refresh",
            json={"refresh_token": refresh},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["user"]["whoop_connected"] is False

    def test_refresh_token_invalid_token(self, client):
        """Test refresh with an invalid (garbage) token."""
        response = client.post(
            "/v1/auth/refresh",
            json={"refresh_token": "not.a.real.token"},
        )

        # verify_token raises AuthenticationError -> caught as 401
        assert response.status_code == 401

    def test_refresh_token_expired(self, client, test_user):
        """Test refresh with an expired refresh token."""
        from jose import jwt
        from config import get_settings

        settings = get_settings()
        expired_payload = {
            "sub": str(test_user.id),
            "exp": datetime.now(timezone.utc) - timedelta(days=1),
            "type": "refresh",
        }
        expired_token = jwt.encode(expired_payload, settings.secret_key, algorithm=settings.algorithm)

        response = client.post(
            "/v1/auth/refresh",
            json={"refresh_token": expired_token},
        )

        # verify_token raises AuthenticationError for expired tokens -> 401
        assert response.status_code == 401

    def test_refresh_token_wrong_type(self, client, test_user):
        """Test refresh with an access token instead of refresh token."""
        access = create_access_token({"sub": str(test_user.id)})

        response = client.post(
            "/v1/auth/refresh",
            json={"refresh_token": access},
        )

        # verify_token checks type == "refresh", raises AuthenticationError -> 401
        assert response.status_code == 401

    def test_refresh_token_user_not_found(self, client):
        """Test refresh when the user ID in the token no longer exists."""
        refresh = create_refresh_token({"sub": "999999"})

        response = client.post(
            "/v1/auth/refresh",
            json={"refresh_token": refresh},
        )

        assert response.status_code == 401
        assert "User not found" in response.json()["detail"]

    def test_refresh_token_missing_body(self, client):
        """Test refresh with no request body."""
        response = client.post("/v1/auth/refresh")
        assert response.status_code == 422

    # ------------------------------------------------------------------ #
    # POST /v1/auth/whoop/exchange
    # ------------------------------------------------------------------ #

    @patch("routers.whoop_auth.whoop_oauth")
    def test_exchange_new_user(self, mock_oauth, client):
        """Test token exchange creates a new user."""
        uid = _unique_id()
        mock_oauth.get_user_info = AsyncMock(return_value={
            "user_id": uid,
            "email": f"exchange_{uid}@example.com",
            "first_name": "New",
            "last_name": "User",
        })

        response = client.post(
            "/v1/auth/whoop/exchange",
            json={
                "whoop_access_token": "whoop_token_abc",
                "whoop_refresh_token": "whoop_refresh_abc",
                "expires_in": 3600,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["user"]["whoop_connected"] is True
        assert data["user"]["email"] == f"exchange_{uid}@example.com"

    @patch("routers.whoop_auth.whoop_oauth")
    def test_exchange_existing_user(self, mock_oauth, client, test_user):
        """Test token exchange updates existing user."""
        mock_oauth.get_user_info = AsyncMock(return_value={
            "user_id": test_user.whoop_user_id,
            "email": test_user.email,
            "first_name": "Updated",
            "last_name": "Name",
        })

        response = client.post(
            "/v1/auth/whoop/exchange",
            json={
                "whoop_access_token": "new_whoop_token",
                "whoop_refresh_token": "new_whoop_refresh",
                "expires_in": 7200,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["user"]["id"] == test_user.id

    @patch("routers.whoop_auth.whoop_oauth")
    def test_exchange_no_email(self, mock_oauth, client):
        """Test token exchange rejects when WHOOP provides no email."""
        mock_oauth.get_user_info = AsyncMock(return_value={
            "user_id": 88888,
            "email": "",
            "first_name": "",
            "last_name": "",
        })

        response = client.post(
            "/v1/auth/whoop/exchange",
            json={"whoop_access_token": "token_no_email"},
        )

        assert response.status_code == 400
        assert "Email not provided" in response.json()["detail"]

    @patch("routers.whoop_auth.whoop_oauth")
    def test_exchange_invalid_token(self, mock_oauth, client):
        """Test token exchange with invalid WHOOP token."""
        from exceptions import AuthenticationError
        mock_oauth.get_user_info = AsyncMock(
            side_effect=AuthenticationError("Invalid access token")
        )

        response = client.post(
            "/v1/auth/whoop/exchange",
            json={"whoop_access_token": "bad_token"},
        )

        assert response.status_code == 401

    def test_exchange_missing_body(self, client):
        """Test token exchange with no request body."""
        response = client.post("/v1/auth/whoop/exchange")
        assert response.status_code == 422

    @patch("routers.whoop_auth.whoop_oauth")
    def test_exchange_no_expires_in(self, mock_oauth, client):
        """Test token exchange without expires_in defaults correctly."""
        uid = _unique_id()
        mock_oauth.get_user_info = AsyncMock(return_value={
            "user_id": uid,
            "email": f"noexpiry_{uid}@example.com",
            "first_name": "No",
            "last_name": "Expiry",
        })

        response = client.post(
            "/v1/auth/whoop/exchange",
            json={"whoop_access_token": "token_no_expiry"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["expires_in"] == 3600  # default

    # ------------------------------------------------------------------ #
    # POST /v1/auth/logout
    # ------------------------------------------------------------------ #

    def test_logout_success(self, client, test_user):
        """Test successful logout clears WHOOP connection."""
        headers = self._auth_headers(test_user.id)

        response = client.post("/v1/auth/logout", headers=headers)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "logged out" in data["message"].lower()

    def test_logout_unauthenticated(self, client):
        """Test logout without auth token returns 401."""
        response = client.post("/v1/auth/logout")
        assert response.status_code == 401

    def test_logout_invalid_token(self, client):
        """Test logout with an invalid bearer token returns 401."""
        response = client.post(
            "/v1/auth/logout",
            headers={"Authorization": "Bearer garbage_token"},
        )
        assert response.status_code == 401

    def test_logout_expired_token(self, client, test_user):
        """Test logout with an expired access token returns 401."""
        from jose import jwt
        from config import get_settings

        settings = get_settings()
        expired_payload = {
            "sub": str(test_user.id),
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
            "type": "access",
        }
        expired_token = jwt.encode(expired_payload, settings.secret_key, algorithm=settings.algorithm)

        response = client.post(
            "/v1/auth/logout",
            headers={"Authorization": f"Bearer {expired_token}"},
        )
        assert response.status_code == 401

    # ------------------------------------------------------------------ #
    # GET /v1/auth/whoop/profile
    # ------------------------------------------------------------------ #

    @patch("routers.whoop_auth.whoop_oauth")
    def test_get_whoop_profile_success(self, mock_oauth, client, test_user):
        """Test fetching WHOOP profile for a connected user."""
        mock_oauth.get_user_info = AsyncMock(return_value=MOCK_WHOOP_USER_INFO)

        headers = self._auth_headers(test_user.id)
        response = client.get("/v1/auth/whoop/profile", headers=headers)

        assert response.status_code == 200
        data = response.json()
        assert "whoop_user_id" in data
        assert "profile_data" in data

    def test_get_whoop_profile_not_connected(self, client, test_user_disconnected):
        """Test fetching WHOOP profile for a disconnected user returns 400."""
        headers = self._auth_headers(test_user_disconnected.id)
        response = client.get("/v1/auth/whoop/profile", headers=headers)

        assert response.status_code == 400
        assert "not connected" in response.json()["detail"].lower()

    @patch("routers.whoop_auth.whoop_oauth")
    def test_get_whoop_profile_expired_token_refreshed(
        self, mock_oauth, client, test_user_expired_whoop
    ):
        """Test that an expired WHOOP token is refreshed before fetching profile."""
        mock_oauth.refresh_access_token = AsyncMock(
            return_value={
                "access_token": "refreshed_whoop_token",
                "refresh_token": "refreshed_whoop_refresh",
                "expires_in": 3600,
            }
        )
        mock_oauth.get_user_info = AsyncMock(return_value=MOCK_WHOOP_USER_INFO)

        headers = self._auth_headers(test_user_expired_whoop.id)
        response = client.get("/v1/auth/whoop/profile", headers=headers)

        assert response.status_code == 200
        mock_oauth.refresh_access_token.assert_called_once()

    @patch("routers.whoop_auth.whoop_oauth")
    def test_get_whoop_profile_refresh_fails_disconnects(
        self, mock_oauth, client, test_user_expired_whoop
    ):
        """Test that a failed WHOOP token refresh disconnects the user."""
        from exceptions import AuthenticationError
        mock_oauth.refresh_access_token = AsyncMock(
            side_effect=AuthenticationError("Refresh failed")
        )

        headers = self._auth_headers(test_user_expired_whoop.id)
        response = client.get("/v1/auth/whoop/profile", headers=headers)

        assert response.status_code == 401
        assert "refresh failed" in response.json()["detail"].lower()

    def test_get_whoop_profile_unauthenticated(self, client):
        """Test fetching WHOOP profile without auth returns 401."""
        response = client.get("/v1/auth/whoop/profile")
        assert response.status_code == 401

    # ------------------------------------------------------------------ #
    # Auth utility function tests (verify_token, create_*_token)
    # ------------------------------------------------------------------ #

    def test_create_access_token_and_verify(self):
        """Test that a created access token can be verified."""
        token = create_access_token({"sub": "42"})
        payload = verify_token(token, "access")
        assert payload["sub"] == "42"
        assert payload["type"] == "access"

    def test_create_refresh_token_and_verify(self):
        """Test that a created refresh token can be verified."""
        token = create_refresh_token({"sub": "42"})
        payload = verify_token(token, "refresh")
        assert payload["sub"] == "42"
        assert payload["type"] == "refresh"

    def test_verify_token_wrong_type_raises(self):
        """Test that verifying a token with wrong type raises AuthenticationError."""
        from exceptions import AuthenticationError
        token = create_access_token({"sub": "42"})
        with pytest.raises(AuthenticationError, match="Invalid token type"):
            verify_token(token, "refresh")

    def test_verify_token_expired_raises(self):
        """Test that verifying an expired token raises AuthenticationError."""
        from exceptions import AuthenticationError
        token = create_access_token({"sub": "42"}, expires_delta=timedelta(seconds=-1))
        with pytest.raises(AuthenticationError):
            verify_token(token, "access")

    def test_verify_token_invalid_jwt_raises(self):
        """Test that verifying a malformed JWT raises AuthenticationError."""
        from exceptions import AuthenticationError
        with pytest.raises(AuthenticationError, match="Invalid token"):
            verify_token("not.a.valid.jwt", "access")

    def test_verify_token_tampered_signature_raises(self):
        """Test that a token signed with a wrong key is rejected."""
        from exceptions import AuthenticationError
        from jose import jwt

        token = jwt.encode(
            {"sub": "42", "type": "access", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            "wrong_secret_key",
            algorithm="HS256",
        )
        with pytest.raises(AuthenticationError, match="Invalid token"):
            verify_token(token, "access")

    # ------------------------------------------------------------------ #
    # Protected route middleware / get_current_user tests
    # ------------------------------------------------------------------ #

    def test_protected_route_no_bearer_header(self, client):
        """Test that routes protected by get_current_user reject missing auth."""
        response = client.post("/v1/auth/logout")
        assert response.status_code == 401
        assert "Not authenticated" in response.json()["detail"]

    def test_protected_route_malformed_bearer(self, client):
        """Test that a malformed bearer token is rejected."""
        response = client.post(
            "/v1/auth/logout",
            headers={"Authorization": "Bearer "},
        )
        assert response.status_code == 401

    def test_protected_route_valid_token_nonexistent_user(self, client):
        """Test that a valid token referencing a deleted user returns 401."""
        headers = self._auth_headers(888888)
        response = client.post("/v1/auth/logout", headers=headers)
        assert response.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
