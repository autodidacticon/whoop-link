"""Authentication utilities for WHOOP Mock Service."""

import secrets
from datetime import datetime, timedelta, timezone

from jose import jwt

from app.config import settings


def create_access_token(user_id: int, scope: str) -> str:
    """Create a JWT access token."""
    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=settings.access_token_expire_seconds
    )

    payload = {
        "sub": str(user_id),
        "scope": scope,
        "exp": expires_at,
        "iat": datetime.now(timezone.utc),
        "type": "access",
    }

    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: int) -> str:
    """Create a JWT refresh token."""
    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=settings.refresh_token_expire_seconds
    )

    payload = {
        "sub": str(user_id),
        "exp": expires_at,
        "iat": datetime.now(timezone.utc),
        "type": "refresh",
    }

    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def verify_token(token: str, token_type: str = "access") -> dict:
    """Verify and decode a JWT token."""
    payload = jwt.decode(
        token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
    )

    if payload.get("type") != token_type:
        raise ValueError(f"Invalid token type. Expected {token_type}")

    return payload


def generate_authorization_code() -> str:
    """Generate a random authorization code."""
    return secrets.token_urlsafe(32)


def generate_state() -> str:
    """Generate a random state parameter."""
    return secrets.token_urlsafe(16)


# In-memory storage for authorization codes (for mock purposes)
# In production, this would be in a database with expiration
_authorization_codes: dict[str, dict] = {}


def store_authorization_code(code: str, user_id: int, scope: str, redirect_uri: str):
    """Store an authorization code."""
    _authorization_codes[code] = {
        "user_id": user_id,
        "scope": scope,
        "redirect_uri": redirect_uri,
        "created_at": datetime.now(timezone.utc),
    }


def get_authorization_code(code: str) -> dict | None:
    """Retrieve and remove an authorization code."""
    return _authorization_codes.pop(code, None)
