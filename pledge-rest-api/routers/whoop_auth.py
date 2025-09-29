"""
Authentication routes for the fitness pledge API.
"""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, select

from auth import get_current_user, whoop_oauth, create_access_token, create_refresh_token, verify_token
from config import get_settings
from database import get_db
from db.models import User
from exceptions import AuthenticationError, NotFoundError
from schemas import AuthResponse, RefreshTokenRequest, SuccessResponse, User as UserSchema

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/whoop/authorize")
async def initiate_whoop_auth(
    redirect_uri: str = Query(..., description="Callback URL for OAuth flow"),
    state: Optional[str] = Query(None, description="Optional state parameter for security"),
    request=None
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
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate OAuth flow: {str(e)}"
        )


@router.get("/whoop/callback")
async def handle_whoop_callback(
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
            existing_user.whoop_token_expires_at = datetime.utcnow() + timedelta(seconds=token_data.get("expires_in", 3600))
            existing_user.whoop_connected = True
            existing_user.updated_at = datetime.utcnow()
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
                whoop_token_expires_at=datetime.utcnow() + timedelta(seconds=token_data.get("expires_in", 3600)),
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


@router.post("/refresh")
async def refresh_token(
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
                    user.whoop_token_expires_at <= datetime.utcnow() + timedelta(minutes=5)):
                    
                    # Refresh Whoop tokens
                    whoop_token_data = await whoop_oauth.refresh_access_token(user.whoop_refresh_token)
                    
                    # Update user with new Whoop tokens
                    user.whoop_access_token = whoop_token_data["access_token"]
                    if "refresh_token" in whoop_token_data:
                        user.whoop_refresh_token = whoop_token_data["refresh_token"]
                    user.whoop_token_expires_at = datetime.utcnow() + timedelta(seconds=whoop_token_data.get("expires_in", 3600))
                    user.updated_at = datetime.utcnow()
                    db.add(user)
                    db.commit()
                    db.refresh(user)
                    
            except AuthenticationError:
                # If Whoop token refresh fails, mark user as disconnected
                user.whoop_connected = False
                user.whoop_access_token = None
                user.whoop_refresh_token = None
                user.whoop_token_expires_at = None
                user.updated_at = datetime.utcnow()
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
async def logout(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Logout user and optionally disconnect Whoop."""
    try:
        # Clear Whoop connection if requested
        # Note: In a real implementation, you might want to add a parameter to control this
        current_user.whoop_connected = False
        current_user.whoop_access_token = None
        current_user.whoop_refresh_token = None
        current_user.whoop_token_expires_at = None
        current_user.updated_at = datetime.utcnow()
        
        db.add(current_user)
        db.commit()
        
        return SuccessResponse(
            success=True,
            message="Successfully logged out"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to logout: {str(e)}"
        )


@router.get("/whoop/profile")
async def get_whoop_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's Whoop profile information."""
    try:
        if not current_user.whoop_connected:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Whoop device not connected"
            )
        
        if not current_user.whoop_access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Whoop access token not available"
            )
        
        # Check if token is expired
        if (current_user.whoop_token_expires_at and 
            current_user.whoop_token_expires_at <= datetime.utcnow()):
            
            if current_user.whoop_refresh_token:
                try:
                    # Try to refresh the token
                    whoop_token_data = await whoop_oauth.refresh_access_token(current_user.whoop_refresh_token)
                    
                    # Update user with new tokens
                    current_user.whoop_access_token = whoop_token_data["access_token"]
                    if "refresh_token" in whoop_token_data:
                        current_user.whoop_refresh_token = whoop_token_data["refresh_token"]
                    current_user.whoop_token_expires_at = datetime.utcnow() + timedelta(seconds=whoop_token_data.get("expires_in", 3600))
                    current_user.updated_at = datetime.utcnow()
                    db.add(current_user)
                    db.commit()
                    db.refresh(current_user)
                    
                except AuthenticationError:
                    # If refresh fails, mark as disconnected
                    current_user.whoop_connected = False
                    current_user.whoop_access_token = None
                    current_user.whoop_refresh_token = None
                    current_user.whoop_token_expires_at = None
                    current_user.updated_at = datetime.utcnow()
                    db.add(current_user)
                    db.commit()
                    db.refresh(current_user)
                    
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
        user_info = await whoop_oauth.get_user_info(current_user.whoop_access_token)
        
        return {
            "whoop_user_id": user_info.get("id"),
            "email": user_info.get("email"),
            "username": user_info.get("username"),
            "first_name": user_info.get("first_name"),
            "last_name": user_info.get("last_name"),
            "profile_data": user_info
        }
        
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
