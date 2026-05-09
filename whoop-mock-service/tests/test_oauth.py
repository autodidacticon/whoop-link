"""Tests for OAuth endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)


def test_authorize_endpoint():
    """Test OAuth authorization endpoint."""
    response = client.get(
        "/oauth/authorize",
        params={
            "response_type": "code",
            "client_id": settings.mock_client_id,
            "redirect_uri": "http://localhost:3000/callback",
            "scope": "read:profile offline",
            "state": "test_state",
        },
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert "code=" in response.headers["location"]
    assert "state=test_state" in response.headers["location"]


def test_authorize_invalid_client():
    """Test authorization with invalid client_id."""
    response = client.get(
        "/oauth/authorize",
        params={
            "response_type": "code",
            "client_id": "invalid_client",
            "redirect_uri": "http://localhost:3000/callback",
            "scope": "read:profile",
        },
    )

    assert response.status_code == 401


def test_token_exchange():
    """Test token exchange with authorization code."""
    # First get authorization code
    auth_response = client.get(
        "/oauth/authorize",
        params={
            "response_type": "code",
            "client_id": settings.mock_client_id,
            "redirect_uri": "http://localhost:3000/callback",
            "scope": "read:profile read:cycles offline",
        },
        follow_redirects=False,
    )

    # Extract code from redirect URL
    location = auth_response.headers["location"]
    code = location.split("code=")[1].split("&")[0] if "&" in location else location.split("code=")[1]

    # Exchange code for tokens
    token_response = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": settings.mock_client_id,
            "client_secret": settings.mock_client_secret,
            "redirect_uri": "http://localhost:3000/callback",
        },
    )

    assert token_response.status_code == 200
    data = token_response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "Bearer"
    assert data["expires_in"] == settings.access_token_expire_seconds
    assert "user_id" in data


def test_token_exchange_invalid_credentials():
    """Test token exchange with invalid client credentials."""
    response = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": "dummy_code",
            "client_id": "wrong_id",
            "client_secret": "wrong_secret",
        },
    )

    assert response.status_code == 401


def test_refresh_token():
    """Test token refresh flow."""
    # First get tokens
    auth_response = client.get(
        "/oauth/authorize",
        params={
            "response_type": "code",
            "client_id": settings.mock_client_id,
            "redirect_uri": "http://localhost:3000/callback",
            "scope": "read:profile offline",
        },
        follow_redirects=False,
    )

    location = auth_response.headers["location"]
    code = location.split("code=")[1]

    token_response = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": settings.mock_client_id,
            "client_secret": settings.mock_client_secret,
            "redirect_uri": "http://localhost:3000/callback",
        },
    )

    refresh_token = token_response.json()["refresh_token"]

    # Use refresh token to get new access token
    refresh_response = client.post(
        "/oauth/token",
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": settings.mock_client_id,
            "client_secret": settings.mock_client_secret,
        },
    )

    assert refresh_response.status_code == 200
    data = refresh_response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "Bearer"
