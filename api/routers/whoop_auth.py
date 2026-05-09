"""
Authentication routes for the fitness pledge API.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlmodel import Session, select

from auth import get_current_user, whoop_oauth, create_access_token, create_refresh_token, verify_token
from config import get_settings
from database import get_db
from db.models import User
from exceptions import AuthenticationError, NotFoundError
from middleware import limiter
from schemas import AuthResponse, RefreshTokenRequest, SuccessResponse, User as UserSchema, WhoopTokenExchangeRequest

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/whoop/authorize")
@limiter.limit("20/minute")
async def initiate_whoop_auth(
    request: Request,
    redirect_uri: str = Query(..., description="Callback URL for OAuth flow"),
    state: Optional[str] = Query(None, description="Optional state parameter for security"),
):
    """Initiate Whoop OAuth flow."""
    try:
        # Validate redirect URI
        settings = get_settings()
        if not redirect_uri.startswith(("http://localhost", "https://")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid redirect URI"
            )
        
        # Generate authorization URL
        auth_url = whoop_oauth.get_authorization_url(redirect_uri, state)
        
        # Return redirect response
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url=auth_url, status_code=status.HTTP_302_FOUND)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate OAuth flow: {str(e)}"
        )


@router.get("/whoop/callback")
@limiter.limit("20/minute")
async def handle_whoop_callback(
    request: Request,
    code: str = Query(..., description="Authorization code from Whoop"),
    state: Optional[str] = Query(None, description="State parameter for security validation"),
    db: Session = Depends(get_db)
):
    """Handle Whoop OAuth callback with complete user creation and token management."""
    try:
        # Get the redirect URI from settings
        settings = get_settings()
        redirect_uri = settings.whoop_redirect_uri or "http://localhost:8000/v1/auth/whoop/callback"
        
        # Exchange code for token
        token_data = await whoop_oauth.exchange_code_for_token(code, redirect_uri)
        
        # Get user info from Whoop
        user_info = await whoop_oauth.get_user_info(token_data["access_token"])
        
        # Extract user data from Whoop response
        whoop_user_id = str(user_info.get("id", ""))
        email = user_info.get("email", "")
        username = user_info.get("username", f"whoop_user_{whoop_user_id}")
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email not provided by Whoop"
            )
        
        # Check if user already exists by Whoop user ID
        statement = select(User).where(User.whoop_user_id == whoop_user_id)
        existing_user = db.exec(statement).first()
        
        if existing_user:
            # Update existing user with new tokens
            existing_user.whoop_access_token = token_data["access_token"]
            existing_user.whoop_refresh_token = token_data.get("refresh_token")
            existing_user.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=token_data.get("expires_in", 3600))
            existing_user.whoop_connected = True
            existing_user.updated_at = datetime.now(timezone.utc)
            db.add(existing_user)
            db.commit()
            db.refresh(existing_user)
            user = existing_user
        else:
            # Create new user
            user = User(
                username=username,
                email=email,
                whoop_user_id=whoop_user_id,
                whoop_access_token=token_data["access_token"],
                whoop_refresh_token=token_data.get("refresh_token"),
                whoop_token_expires_at=datetime.now(timezone.utc) + timedelta(seconds=token_data.get("expires_in", 3600)),
                whoop_connected=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        
        # Generate JWT tokens
        access_token = create_access_token(data={"sub": str(user.id)})
        refresh_token = create_refresh_token(data={"sub": str(user.id)})
        
        # Convert to response schema
        user_schema = UserSchema(
            id=user.id,
            username=user.username,
            email=user.email,
            whoop_user_id=user.whoop_user_id,
            whoop_connected=user.whoop_connected,
            created_at=user.created_at,
            updated_at=user.updated_at
        )
        
        return AuthResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=token_data.get("expires_in", 3600),
            user=user_schema
        )
        
    except HTTPException:
        raise
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to handle OAuth callback: {str(e)}"
        )


@router.post("/whoop/exchange", response_model=AuthResponse)
@limiter.limit("20/minute")
async def exchange_whoop_token(
    request: Request,
    request_data: WhoopTokenExchangeRequest,
    db: Session = Depends(get_db)
):
    """
    Exchange a Whoop OAuth access token for backend JWT tokens.

    This endpoint is called by NextAuth after successful Whoop OAuth.
    It validates the Whoop token, creates/updates the user, and issues backend JWT tokens.
    """
    try:
        # Validate Whoop token by getting user info
        user_info = await whoop_oauth.get_user_info(request_data.whoop_access_token)

        # Extract user data from Whoop response
        whoop_user_id = str(user_info.get("user_id", ""))
        email = user_info.get("email", "")
        first_name = user_info.get("first_name", "")
        last_name = user_info.get("last_name", "")
        username = f"{first_name}_{last_name}".lower() if first_name and last_name else f"whoop_user_{whoop_user_id}"

        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email not provided by Whoop"
            )

        # Check if user already exists by Whoop user ID or email
        statement = select(User).where(
            (User.whoop_user_id == whoop_user_id) | (User.email == email)
        )
        existing_user = db.exec(statement).first()

        if existing_user:
            # Update existing user with new tokens and Whoop ID
            existing_user.whoop_user_id = whoop_user_id
            existing_user.whoop_access_token = request_data.whoop_access_token
            existing_user.whoop_refresh_token = request_data.whoop_refresh_token
            if request_data.expires_in:
                existing_user.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=request_data.expires_in)
            existing_user.whoop_connected = True
            existing_user.updated_at = datetime.now(timezone.utc)
            # Update username if it changed
            if existing_user.username != username:
                existing_user.username = username
            db.add(existing_user)
            db.commit()
            db.refresh(existing_user)
            user = existing_user
        else:
            # Create new user
            user = User(
                username=username,
                email=email,
                whoop_user_id=whoop_user_id,
                whoop_access_token=request_data.whoop_access_token,
                whoop_refresh_token=request_data.whoop_refresh_token,
                whoop_token_expires_at=datetime.now(timezone.utc) + timedelta(seconds=request_data.expires_in or 3600) if request_data.expires_in else None,
                whoop_connected=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        # Generate backend JWT tokens
        access_token = create_access_token(data={"sub": str(user.id)})
        refresh_token = create_refresh_token(data={"sub": str(user.id)})

        # Convert to response schema
        user_schema = UserSchema(
            id=user.id,
            username=user.username,
            email=user.email,
            whoop_user_id=user.whoop_user_id,
            whoop_connected=user.whoop_connected,
            created_at=user.created_at,
            updated_at=user.updated_at
        )

        return AuthResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=request_data.expires_in or 3600,
            user=user_schema
        )

    except HTTPException:
        raise
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid Whoop token: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to exchange token: {str(e)}"
        )


@router.post("/refresh")
@limiter.limit("30/minute")
async def refresh_token(
    request: Request,
    request_data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    """Refresh access token with proper validation and Whoop token refresh."""
    try:
        # Verify refresh token
        payload = verify_token(request_data.refresh_token, "refresh")
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        # Get user from database
        statement = select(User).where(User.id == int(user_id))
        user = db.exec(statement).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        # Check if user has Whoop connection and refresh Whoop tokens if needed
        if user.whoop_connected and user.whoop_refresh_token:
            try:
                # Check if Whoop token is expired or about to expire
                if (user.whoop_token_expires_at and
                    (user.whoop_token_expires_at.replace(tzinfo=timezone.utc) if user.whoop_token_expires_at.tzinfo is None else user.whoop_token_expires_at) <= datetime.now(timezone.utc) + timedelta(minutes=5)):
                    
                    # Refresh Whoop tokens
                    whoop_token_data = await whoop_oauth.refresh_access_token(user.whoop_refresh_token)
                    
                    # Update user with new Whoop tokens
                    user.whoop_access_token = whoop_token_data["access_token"]
                    if "refresh_token" in whoop_token_data:
                        user.whoop_refresh_token = whoop_token_data["refresh_token"]
                    user.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=whoop_token_data.get("expires_in", 3600))
                    user.updated_at = datetime.now(timezone.utc)
                    db.add(user)
                    db.commit()
                    db.refresh(user)
                    
            except AuthenticationError:
                # If Whoop token refresh fails, mark user as disconnected
                user.whoop_connected = False
                user.whoop_access_token = None
                user.whoop_refresh_token = None
                user.whoop_token_expires_at = None
                user.updated_at = datetime.now(timezone.utc)
                db.add(user)
                db.commit()
                db.refresh(user)
        
        # Generate new JWT tokens
        access_token = create_access_token(data={"sub": str(user.id)})
        refresh_token = create_refresh_token(data={"sub": str(user.id)})
        
        # Convert to response schema
        user_schema = UserSchema(
            id=user.id,
            username=user.username,
            email=user.email,
            whoop_user_id=user.whoop_user_id,
            whoop_connected=user.whoop_connected,
            created_at=user.created_at,
            updated_at=user.updated_at
        )
        
        return AuthResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=3600,  # JWT token expiration
            user=user_schema
        )
        
    except HTTPException:
        raise
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to refresh token: {str(e)}"
        )


@router.post("/logout")
@limiter.limit("20/minute")
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Logout user and optionally disconnect Whoop."""
    try:
        # Re-fetch user in this session to avoid cross-session issues
        statement = select(User).where(User.id == current_user.id)
        user = db.exec(statement).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        user.whoop_connected = False
        user.whoop_access_token = None
        user.whoop_refresh_token = None
        user.whoop_token_expires_at = None
        user.updated_at = datetime.now(timezone.utc)

        db.add(user)
        db.commit()
        
        return SuccessResponse(
            success=True,
            message="Successfully logged out"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to logout: {str(e)}"
        )


@router.get("/whoop/profile")
@limiter.limit("30/minute")
async def get_whoop_profile(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's Whoop profile information."""
    try:
        # Re-fetch user in this session to avoid cross-session issues
        statement = select(User).where(User.id == current_user.id)
        user = db.exec(statement).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        if not user.whoop_connected:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Whoop device not connected"
            )

        if not user.whoop_access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Whoop access token not available"
            )

        # Check if token is expired
        if (user.whoop_token_expires_at and
            (user.whoop_token_expires_at.replace(tzinfo=timezone.utc) if user.whoop_token_expires_at.tzinfo is None else user.whoop_token_expires_at) <= datetime.now(timezone.utc)):

            if user.whoop_refresh_token:
                try:
                    # Try to refresh the token
                    whoop_token_data = await whoop_oauth.refresh_access_token(user.whoop_refresh_token)

                    # Update user with new tokens
                    user.whoop_access_token = whoop_token_data["access_token"]
                    if "refresh_token" in whoop_token_data:
                        user.whoop_refresh_token = whoop_token_data["refresh_token"]
                    user.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=whoop_token_data.get("expires_in", 3600))
                    user.updated_at = datetime.now(timezone.utc)
                    db.add(user)
                    db.commit()
                    db.refresh(user)

                except AuthenticationError:
                    # If refresh fails, mark as disconnected
                    user.whoop_connected = False
                    user.whoop_access_token = None
                    user.whoop_refresh_token = None
                    user.whoop_token_expires_at = None
                    user.updated_at = datetime.now(timezone.utc)
                    db.add(user)
                    db.commit()
                    db.refresh(user)

                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Whoop token expired and refresh failed"
                    )
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Whoop token expired and no refresh token available"
                )

        # Get user profile from Whoop
        user_info = await whoop_oauth.get_user_info(user.whoop_access_token)
        
        return {
            "whoop_user_id": user_info.get("id"),
            "email": user_info.get("email"),
            "username": user_info.get("username"),
            "first_name": user_info.get("first_name"),
            "last_name": user_info.get("last_name"),
            "profile_data": user_info
        }
        
    except HTTPException:
        raise
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get Whoop profile: {str(e)}"
        )
