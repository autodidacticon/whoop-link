"""User profile endpoints for WHOOP Mock Service."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth import verify_token
from app.fixture_loader import fixture_loader
from app.models import ErrorResponse, UserProfile

router = APIRouter(prefix="/v1/user", tags=["user"])
security = HTTPBearer()


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> int:
    """Verify token and extract user_id."""
    try:
        payload = verify_token(credentials.credentials)
        return int(payload["sub"])
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ErrorResponse(
                error="invalid_token", error_description="Invalid or expired token"
            ).model_dump(),
        )


@router.get("/profile/basic", response_model=UserProfile)
async def get_user_profile(user_id: int = Depends(get_current_user_id)):
    """
    Get basic user profile.

    Returns mock user profile data based on the authenticated user.
    Can be customized via fixtures/users.json fixture file.
    """

    def generate_user_profile():
        """Generate default user profile."""
        return {
            "user_id": user_id,
            "email": f"user{user_id}@example.com",
            "first_name": "Test",
            "last_name": "User",
        }

    # Load from fixture or generate
    profile_data = fixture_loader.load_or_generate("users", generate_user_profile)

    # If fixture contains multiple users, find matching user_id
    if isinstance(profile_data, dict) and "users" in profile_data:
        users = profile_data["users"]
        # Find user by user_id or use first user
        user_data = next(
            (u for u in users if u.get("user_id") == user_id), users[0] if users else generate_user_profile()
        )
    elif isinstance(profile_data, list):
        # If fixture is a list of users
        user_data = next(
            (u for u in profile_data if u.get("user_id") == user_id),
            profile_data[0] if profile_data else generate_user_profile(),
        )
    else:
        # Single user object or generated data
        user_data = profile_data

    # Ensure user_id matches authenticated user
    if isinstance(user_data, dict):
        user_data["user_id"] = user_id

    return UserProfile(**user_data) if isinstance(user_data, dict) else user_data
