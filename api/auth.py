"""
Authentication and authorization for the fitness pledge API.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from sqlmodel import Session, select

from config import get_settings
from database import get_db_session
from db.models import User
from exceptions import AuthenticationError, AuthorizationError

# JWT token scheme — Bearer token auth via Authorization header.
# This inherently mitigates CSRF attacks since tokens are not sent automatically
# by the browser (unlike cookies). No explicit CSRF protection is needed.
security = HTTPBearer(auto_error=False)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    settings = get_settings()
    
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt


def create_refresh_token(data: dict) -> str:
    """Create a JWT refresh token."""
    settings = get_settings()
    
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt


def verify_token(token: str, token_type: str = "access") -> dict:
    """Verify and decode a JWT token."""
    settings = get_settings()
    
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        
        # Check token type
        if payload.get("type") != token_type:
            raise AuthenticationError("Invalid token type")
        
        # Check expiration
        exp = payload.get("exp")
        if exp is None or datetime.now(tz=timezone.utc) > datetime.fromtimestamp(exp, tz=timezone.utc):
            raise AuthenticationError("Token has expired")
        
        return payload
        
    except JWTError as e:
        raise AuthenticationError(f"Invalid token: {str(e)}")


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> User:
    """Get the current authenticated user from backend JWT token."""
    try:
        # Missing credentials -> 401
        if credentials is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = credentials.credentials
        db = get_db_session()

        # Verify JWT token
        payload = verify_token(token)
        user_id = payload.get("sub")

        if not user_id:
            raise AuthenticationError("Invalid token: missing user ID")

        # Get user from database
        statement = select(User).where(User.id == int(user_id))
        user = db.exec(statement).first()

        if not user:
            raise AuthenticationError("User not found")

        return user

    except HTTPException:
        # Bubble up explicit HTTP errors
        raise
    except AuthenticationError as e:
        # Authentication-specific errors
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        # Normalize other errors to 401
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Get the current active user."""
    if not current_user.whoop_connected:
        raise AuthorizationError("Whoop device not connected")
    
    return current_user


def require_whoop_connection(current_user: User = Depends(get_current_user)) -> User:
    """Require Whoop device connection."""
    if not current_user.whoop_connected:
        raise AuthorizationError("Whoop device connection required")
    
    return current_user


def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
) -> Optional[User]:
    """Get the current user if authenticated, otherwise None."""
    if credentials is None:
        return None

    try:
        return get_current_user(credentials)
    except Exception:
        return None


def is_admin(current_user: User = Depends(get_current_user)) -> User:
    """Verify the current user is an admin."""
    settings = get_settings()

    if current_user.id != settings.admin_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    return current_user




class WhoopOAuth:
    """Whoop OAuth integration with comprehensive error handling and rate limiting."""

    # Retry configuration for WHOOP API calls
    MAX_RETRIES = 3
    RETRY_BASE_DELAY = 1.0  # seconds
    RETRY_MAX_DELAY = 30.0  # seconds

    def __init__(self):
        self.settings = get_settings()
        self._rate_limit_cache = {}  # Simple in-memory rate limiting

        # Determine base URL based on mode
        if self.settings.whoop_api_mode == "mock":
            self.base_url = self.settings.whoop_mock_url
            self.token_url = f"{self.base_url}/oauth/token"
            self.auth_url = f"{self.base_url}/oauth/authorize"
            self.profile_url = f"{self.base_url}/v1/user/profile/basic"
            # Use mock credentials if not explicitly set
            if not self.settings.whoop_client_id or self.settings.whoop_client_id == "e42882e9-2be8-4414-95c1-d667adb8b5d8":
                self.settings.whoop_client_id = "mock_client_id"
                self.settings.whoop_client_secret = "mock_client_secret"
        else:
            self.base_url = self.settings.whoop_api_base_url
            self.token_url = f"{self.base_url}/oauth/oauth2/token"
            self.auth_url = f"{self.base_url}/oauth/oauth2/auth"
            self.profile_url = f"{self.base_url}/developer/v1/user/profile/basic"

        # Log configuration on initialization
        import structlog
        logger = structlog.get_logger()
        logger.info(
            "whoop_oauth_initialized",
            mode=self.settings.whoop_api_mode,
            base_url=self.base_url,
            token_url=self.token_url,
            auth_url=self.auth_url,
            profile_url=self.profile_url,
        )
    
    async def _request_with_retry(self, method: str, url: str, **kwargs) -> "httpx.Response":
        """Execute an httpx request with exponential backoff retry for 429 and 5xx errors."""
        import asyncio
        import httpx

        last_exception = None
        for attempt in range(self.MAX_RETRIES + 1):
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await getattr(client, method)(url, **kwargs)

                # Retry on 429 or 5xx
                if response.status_code in (429, 500, 502, 503, 504) and attempt < self.MAX_RETRIES:
                    retry_after = response.headers.get("Retry-After")
                    if retry_after:
                        try:
                            delay = float(retry_after)
                        except (ValueError, TypeError):
                            delay = self.RETRY_BASE_DELAY * (2 ** attempt)
                    else:
                        delay = self.RETRY_BASE_DELAY * (2 ** attempt)
                    delay = min(delay, self.RETRY_MAX_DELAY)

                    import structlog
                    structlog.get_logger().warning(
                        "whoop_api_retry",
                        status=response.status_code,
                        attempt=attempt + 1,
                        max_retries=self.MAX_RETRIES + 1,
                        delay=delay,
                        url=url,
                    )
                    await asyncio.sleep(delay)
                    continue

                return response

            except (httpx.TimeoutException, httpx.ConnectError) as e:
                last_exception = e
                if attempt < self.MAX_RETRIES:
                    delay = min(self.RETRY_BASE_DELAY * (2 ** attempt), self.RETRY_MAX_DELAY)
                    import structlog
                    structlog.get_logger().warning(
                        "whoop_api_connection_retry",
                        error=str(e),
                        attempt=attempt + 1,
                        max_retries=self.MAX_RETRIES + 1,
                        delay=delay,
                        url=url,
                    )
                    await asyncio.sleep(delay)
                    continue
                raise

        # If we exhausted retries on a response (429/5xx), return the last response
        # so the caller can handle it
        return response

    def get_authorization_url(self, redirect_uri: str, state: Optional[str] = None) -> str:
        """Get Whoop OAuth authorization URL with proper validation."""
        if not self.settings.whoop_client_id:
            raise AuthenticationError("Whoop client ID not configured")

        if not redirect_uri:
            raise AuthenticationError("Redirect URI is required")

        # Validate redirect URI format
        if not redirect_uri.startswith(("http://localhost", "https://")):
            raise AuthenticationError("Invalid redirect URI format")

        params = {
            "response_type": "code",
            "client_id": self.settings.whoop_client_id,
            "redirect_uri": redirect_uri,
            "scope": "read:cycles read:recovery read:workout read:sleep read:profile offline",
        }

        if state:
            params["state"] = state

        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        return f"{self.auth_url}?{query_string}"
    
    async def exchange_code_for_token(self, code: str, redirect_uri: str) -> dict:
        """Exchange authorization code for access token with comprehensive error handling."""
        if not code:
            raise AuthenticationError("Authorization code is required")

        if not self.settings.whoop_client_id or not self.settings.whoop_client_secret:
            raise AuthenticationError("Whoop OAuth credentials not configured")

        import httpx
        import time

        # Check rate limiting
        current_time = time.time()
        if self._is_rate_limited("token_exchange", current_time):
            raise AuthenticationError("Rate limit exceeded for token exchange")

        try:
            response = await self._request_with_retry(
                "post",
                self.token_url,
                data={
                    "grant_type": "authorization_code",
                    "client_id": self.settings.whoop_client_id,
                    "client_secret": self.settings.whoop_client_secret,
                    "code": code,
                    "redirect_uri": redirect_uri,
                },
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "User-Agent": f"{self.settings.app_name}/{self.settings.app_version}"
                }
            )

            # Update rate limiting
            self._update_rate_limit("token_exchange", current_time)

            if response.status_code == 400:
                error_data = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
                error_description = error_data.get("error_description", "Invalid authorization code")
                raise AuthenticationError(f"Token exchange failed: {error_description}")
            elif response.status_code == 401:
                raise AuthenticationError("Invalid OAuth credentials")
            elif response.status_code == 429:
                raise AuthenticationError("Rate limit exceeded by Whoop API")
            elif response.status_code != 200:
                raise AuthenticationError(f"Token exchange failed with status {response.status_code}")

            token_data = response.json()

            # Validate token response
            if "access_token" not in token_data:
                raise AuthenticationError("Invalid token response from Whoop")

            return token_data

        except httpx.TimeoutException:
            raise AuthenticationError("Whoop API request timed out")
        except httpx.ConnectError:
            raise AuthenticationError("Failed to connect to Whoop API")
        except Exception as e:
            if isinstance(e, AuthenticationError):
                raise
            raise AuthenticationError(f"Unexpected error during token exchange: {str(e)}")
    
    async def refresh_access_token(self, refresh_token: str) -> dict:
        """Refresh access token using refresh token with comprehensive error handling."""
        if not refresh_token:
            raise AuthenticationError("Refresh token is required")

        if not self.settings.whoop_client_id or not self.settings.whoop_client_secret:
            raise AuthenticationError("Whoop OAuth credentials not configured")

        import httpx
        import time

        # Check rate limiting
        current_time = time.time()
        if self._is_rate_limited("token_refresh", current_time):
            raise AuthenticationError("Rate limit exceeded for token refresh")

        try:
            response = await self._request_with_retry(
                "post",
                self.token_url,
                data={
                    "grant_type": "refresh_token",
                    "client_id": self.settings.whoop_client_id,
                    "client_secret": self.settings.whoop_client_secret,
                    "refresh_token": refresh_token,
                },
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "User-Agent": f"{self.settings.app_name}/{self.settings.app_version}"
                }
            )

            # Update rate limiting
            self._update_rate_limit("token_refresh", current_time)

            if response.status_code == 400:
                error_data = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
                error_description = error_data.get("error_description", "Invalid refresh token")
                raise AuthenticationError(f"Token refresh failed: {error_description}")
            elif response.status_code == 401:
                raise AuthenticationError("Invalid refresh token")
            elif response.status_code == 429:
                raise AuthenticationError("Rate limit exceeded by Whoop API")
            elif response.status_code != 200:
                raise AuthenticationError(f"Token refresh failed with status {response.status_code}")

            token_data = response.json()

            # Validate token response
            if "access_token" not in token_data:
                raise AuthenticationError("Invalid token response from Whoop")

            return token_data

        except httpx.TimeoutException:
            raise AuthenticationError("Whoop API request timed out")
        except httpx.ConnectError:
            raise AuthenticationError("Failed to connect to Whoop API")
        except Exception as e:
            if isinstance(e, AuthenticationError):
                raise
            raise AuthenticationError(f"Unexpected error during token refresh: {str(e)}")
    
    async def get_user_info(self, access_token: str) -> dict:
        """Get user information from Whoop API with comprehensive error handling."""
        if not access_token:
            raise AuthenticationError("Access token is required")

        import time

        # Check rate limiting
        current_time = time.time()
        if self._is_rate_limited("user_info", current_time):
            raise AuthenticationError("Rate limit exceeded for user info requests")

        try:
            # In mock mode, use direct HTTP call to mock service
            if self.settings.whoop_api_mode == "mock":
                response = await self._request_with_retry(
                    "get",
                    self.profile_url,
                    headers={"Authorization": f"Bearer {access_token}"}
                )

                if response.status_code == 401:
                    raise AuthenticationError("Invalid access token")
                elif response.status_code != 200:
                    raise AuthenticationError(f"Failed to get user info: status {response.status_code}")

                # Update rate limiting
                self._update_rate_limit("user_info", current_time)

                return response.json()
            else:
                # In production mode, use the whoop_client library
                from whoop_client import UserApi, Configuration
                from whoop_client.api_client import ApiClient

                # Configure the API client with the access token
                configuration = Configuration()
                configuration.access_token = access_token
                configuration.host = f"{self.base_url}/developer"
                api_client = ApiClient(configuration)

                # Create UserApi instance with the configured client
                user_api_instance = UserApi(api_client)

                # Get user profile
                profile = await user_api_instance.get_profile_basic()

                # Update rate limiting
                self._update_rate_limit("user_info", current_time)

                return profile.to_dict()

        except Exception as e:
            if isinstance(e, AuthenticationError):
                raise
            raise AuthenticationError(f"Failed to get user info from Whoop: {str(e)}")

    def _is_rate_limited(self, operation: str, current_time: float) -> bool:
        """Check if operation is rate limited."""
        if operation not in self._rate_limit_cache:
            return False
        
        last_request_time = self._rate_limit_cache[operation]
        # Rate limit: 1 request per second per operation
        return (current_time - last_request_time) < 1.0
    
    def _update_rate_limit(self, operation: str, current_time: float) -> None:
        """Update rate limit tracking for operation."""
        self._rate_limit_cache[operation] = current_time


# Global Whoop OAuth instance
whoop_oauth = WhoopOAuth()
