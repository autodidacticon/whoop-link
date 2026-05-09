"""
User routes for the fitness pledge API.
"""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlmodel import Session, select

from auth import get_current_user, whoop_oauth
from database import get_db
from db.models import User as UserModel, Pledge as PledgeModel, PledgeStatus
from exceptions import NotFoundError, AuthorizationError, AuthenticationError
from middleware import limiter
from schemas import (
    User, UserDetail, UserListResponse, UserPledgeStats, UserUpdate,
    PaginationInfo
)
from dateutil import parser

router = APIRouter(prefix="/users", tags=["Users"])


def _compute_pledge_stats(db: Session, user_id: int) -> UserPledgeStats:
    """Compute real pledge statistics for a user from the database."""
    # Total pledges
    total_pledges = db.exec(
        select(func.count()).select_from(PledgeModel).where(PledgeModel.user_id == user_id)
    ).one()

    # Completed pledges
    completed_pledges = db.exec(
        select(func.count()).select_from(PledgeModel).where(
            PledgeModel.user_id == user_id,
            PledgeModel.status == PledgeStatus.completed
        )
    ).one()

    # Failed pledges
    failed_pledges = db.exec(
        select(func.count()).select_from(PledgeModel).where(
            PledgeModel.user_id == user_id,
            PledgeModel.status == PledgeStatus.failed
        )
    ).one()

    # Active pledges
    active_pledges = db.exec(
        select(func.count()).select_from(PledgeModel).where(
            PledgeModel.user_id == user_id,
            PledgeModel.status == PledgeStatus.active
        )
    ).one()

    # Completion rate
    finished = completed_pledges + failed_pledges
    completion_rate = (completed_pledges / finished) if finished > 0 else 0.0

    # Total amount pledged
    total_amount_pledged = db.exec(
        select(func.coalesce(func.sum(PledgeModel.amount), 0)).where(
            PledgeModel.user_id == user_id
        )
    ).one()

    # Total amount lost (failed pledges)
    total_amount_lost = db.exec(
        select(func.coalesce(func.sum(PledgeModel.amount), 0)).where(
            PledgeModel.user_id == user_id,
            PledgeModel.status == PledgeStatus.failed
        )
    ).one()

    return UserPledgeStats(
        total_pledges=total_pledges,
        completed_pledges=completed_pledges,
        failed_pledges=failed_pledges,
        active_pledges=active_pledges,
        completion_rate=float(completion_rate),
        total_amount_pledged=Decimal(str(total_amount_pledged)),
        total_amount_lost=Decimal(str(total_amount_lost)),
    )


@router.get("/me", response_model=User)
@limiter.limit("100/minute")
async def get_current_user_profile(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    """Get current user profile."""
    return current_user


@router.put("/me", response_model=User)
@limiter.limit("30/minute")
async def update_current_user(
    request: Request,
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
):
    """Update current user profile."""
    try:
        from sqlmodel import Session, select
        from datetime import datetime
        # Persist updates with uniqueness validation
        db: Session
        for db in get_db():
            # Reload current user in this session
            user = db.get(UserModel, current_user.id)
            if user is None:
                raise NotFoundError("User not found")
            # Validate unique username/email if provided
            if user_update.username and user_update.username != user.username:
                exists = db.exec(select(UserModel).where(UserModel.username == user_update.username)).first()
                if exists and exists.id != user.id:
                    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken")
                user.username = user_update.username
            if user_update.email and user_update.email != user.email:
                exists = db.exec(select(UserModel).where(UserModel.email == user_update.email)).first()
                if exists and exists.id != user.id:
                    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already taken")
                user.email = user_update.email
            user.updated_at = datetime.now(timezone.utc)
            db.add(user)
            db.commit()
            db.refresh(user)
            # Map to schema.User
            return User(
                id=user.id,
                username=user.username,
                email=user.email,
                whoop_user_id=user.whoop_user_id,
                whoop_connected=user.whoop_connected,
                created_at=user.created_at,
                updated_at=user.updated_at,
            )
        
    except HTTPException:
        # Re-raise HTTPExceptions (like 409 conflicts) without modification
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update user: {str(e)}"
        )


@router.get("", response_model=UserListResponse)
@limiter.limit("100/minute")
async def list_users(
    request: Request,
    page: int = Query(1, ge=1, description="Page number for pagination"),
    limit: int = Query(20, ge=1, le=100, description="Number of users per page"),
    sort_by: str = Query("completion_rate", description="Field to sort by"),
    sort_order: str = Query("desc", description="Sort order"),
    search: Optional[str] = Query(None, description="Search by username or email"),
    current_user: User = Depends(get_current_user),
):
    """List all users."""
    try:
        # Only accessible to authenticated users; admin checks can be added later
        db: Session
        for db in get_db():
            stmt = select(UserModel)
            if search:
                like = f"%{search}%"
                stmt = stmt.where((UserModel.username.ilike(like)) | (UserModel.email.ilike(like)))
            # Sorting: whitelist fields for DB-level sort
            sort_by_completion_rate = sort_by == "completion_rate"
            sort_map = {
                "id": UserModel.id,
                "username": UserModel.username,
                "email": UserModel.email,
                "created_at": UserModel.created_at,
                "updated_at": UserModel.updated_at,
            }
            if not sort_by_completion_rate:
                sort_col = sort_map.get(sort_by, UserModel.created_at)
                if sort_order.lower() == "asc":
                    stmt = stmt.order_by(sort_col.asc())
                else:
                    stmt = stmt.order_by(sort_col.desc())
            # Count total
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total = db.exec(count_stmt).one()
            # Pagination (deferred if sorting by completion_rate)
            if sort_by_completion_rate:
                # Fetch all matching users, compute stats, sort in-memory, then paginate
                rows = db.exec(stmt).all()
                users = []
                for u in rows:
                    stats = _compute_pledge_stats(db, u.id)
                    users.append(
                        UserDetail(
                            id=u.id,
                            username=u.username,
                            email=u.email,
                            whoop_user_id=u.whoop_user_id,
                            whoop_connected=u.whoop_connected,
                            created_at=u.created_at,
                            updated_at=u.updated_at,
                            pledge_stats=stats,
                        )
                    )
                reverse = sort_order.lower() != "asc"
                users.sort(key=lambda u: u.pledge_stats.completion_rate, reverse=reverse)
                # Apply pagination
                offset = (page - 1) * limit
                users = users[offset:offset + limit]
            else:
                offset = (page - 1) * limit
                stmt = stmt.offset(offset).limit(limit)
                rows = db.exec(stmt).all()
                users = []
                for u in rows:
                    users.append(
                        UserDetail(
                            id=u.id,
                            username=u.username,
                            email=u.email,
                            whoop_user_id=u.whoop_user_id,
                            whoop_connected=u.whoop_connected,
                            created_at=u.created_at,
                            updated_at=u.updated_at,
                            pledge_stats=_compute_pledge_stats(db, u.id),
                        )
                    )
            pages = (total + limit - 1) // limit if limit else 1
            pagination = PaginationInfo(
                page=page,
                limit=limit,
                total=total,
                pages=pages,
                has_next=page < pages,
                has_prev=page > 1,
            )
            return UserListResponse(users=users, pagination=pagination)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list users: {str(e)}"
        )


@router.get("/{user_id}", response_model=UserDetail)
@limiter.limit("100/minute")
async def get_user_by_id(
    request: Request,
    user_id: int,
    current_user: User = Depends(get_current_user),
):
    """Get user by ID."""
    try:
        db: Session
        for db in get_db():
            user = db.get(UserModel, user_id)
            if not user:
                raise NotFoundError()
            # Basic authorization placeholder; allow self or any authenticated for now
            return UserDetail(
                id=user.id,
                username=user.username,
                email=user.email,
                whoop_user_id=user.whoop_user_id,
                whoop_connected=user.whoop_connected,
                created_at=user.created_at,
                updated_at=user.updated_at,
                pledge_stats=_compute_pledge_stats(db, user.id),
            )
        
    except NotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    except AuthorizationError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get user: {str(e)}"
        )


@router.get("/{user_id}/workout")
@limiter.limit("30/minute")
async def get_user_workouts(
    request: Request,
    user_id: int,
    start: Optional[str] = Query(None, description="Start time in ISO 8601 format"),
    end: Optional[str] = Query(None, description="End time in ISO 8601 format"),
    limit: Optional[int] = Query(25, ge=1, le=50, description="Maximum number of workouts to return"),
    nextToken: Optional[str] = Query(None, alias="nextToken", description="Pagination token"),
    current_user: User = Depends(get_current_user),
):
    """
    Get user's workout data from Whoop API.

    This endpoint proxies the Whoop API workout collection endpoint, retrieving
    workout data for the specified user. The requesting user must be either the
    target user or have admin privileges.

    This implements the security best practice of keeping user WHOOP tokens within
    the API boundary - the evaluator service or other clients request workout data
    from this endpoint rather than handling user tokens directly.
    """
    try:
        from sqlmodel import Session
        from config import get_settings

        settings = get_settings()

        # Get target user from database
        db: Session
        for db in get_db():
            target_user = db.get(UserModel, user_id)
            if not target_user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )

            # Authorization: user can access their own data, or admin can access any
            if current_user.id != target_user.id and current_user.id != settings.admin_id and current_user.username != "evaluator-service":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied. You can only access your own workout data."
                )

            # Check Whoop connection
            if not target_user.whoop_connected:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User does not have an active Whoop connection"
                )

            if not target_user.whoop_access_token:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User Whoop access token not available"
                )

            # Check if token is expired and refresh if needed
            access_token = target_user.whoop_access_token
            if target_user.whoop_token_expires_at and (target_user.whoop_token_expires_at.replace(tzinfo=timezone.utc) if target_user.whoop_token_expires_at.tzinfo is None else target_user.whoop_token_expires_at.astimezone(tz=timezone.utc)) <= datetime.now(tz=timezone.utc):
                if target_user.whoop_refresh_token:
                    try:
                        # Refresh the token
                        token_data = await whoop_oauth.refresh_access_token(target_user.whoop_refresh_token)

                        # Update user with new tokens
                        target_user.whoop_access_token = token_data["access_token"]
                        if "refresh_token" in token_data:
                            target_user.whoop_refresh_token = token_data["refresh_token"]
                        target_user.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(
                            seconds=token_data.get("expires_in", 3600)
                        )
                        target_user.updated_at = datetime.now(timezone.utc)
                        db.add(target_user)
                        db.commit()
                        db.refresh(target_user)

                        access_token = target_user.whoop_access_token

                    except AuthenticationError:
                        # Mark user as disconnected if refresh fails
                        target_user.whoop_connected = False
                        target_user.whoop_access_token = None
                        target_user.whoop_refresh_token = None
                        target_user.whoop_token_expires_at = None
                        target_user.updated_at = datetime.now(timezone.utc)
                        db.add(target_user)
                        db.commit()

                        raise HTTPException(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Whoop token expired and refresh failed. Please reconnect your Whoop device."
                        )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Whoop token expired and no refresh token available"
                    )

            # Fetch workout data from Whoop API
            try:
                from whoop_client import WorkoutApi, Configuration
                from whoop_client.api_client import ApiClient

                # Configure API client with user's access token and correct base URL
                configuration = Configuration(host=whoop_oauth.base_url)
                configuration.access_token = access_token
                api_client = ApiClient(configuration)

                # Create WorkoutApi instance
                workout_api = WorkoutApi(api_client)

                # Set default time range if not provided (last 7 days)
                if not start:
                    start = datetime.now(tz=timezone.utc) - timedelta(days=7)
                else:
                    start = parser.isoparse(start)

                if not end:
                    end = datetime.now(tz=timezone.utc)
                else:
                    end = parser.isoparse(end)

                # Fetch workouts from Whoop API
                workout_collection = await workout_api.get_workout_collection(
                    start=start,
                    end=end,
                    limit=limit,
                    next_token=nextToken
                )

                # Convert to dict and return
                return workout_collection.to_dict()

            except Exception as e:
                # Handle Whoop API errors
                error_msg = str(e)
                if "401" in error_msg or "Unauthorized" in error_msg:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail=f"Whoop API authentication failed: {error_msg}"
                    )
                elif "403" in error_msg or "Forbidden" in error_msg:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Whoop API access forbidden: {error_msg}"
                    )
                elif "429" in error_msg or "rate limit" in error_msg.lower():
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Whoop API rate limit exceeded. Please try again later."
                    )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"Failed to fetch workout data from Whoop: {error_msg}"
                    )

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get user workouts: {str(e)}"
        )


@router.get("/{user_id}/recovery")
@limiter.limit("30/minute")
async def get_user_recovery(
    request: Request,
    user_id: int,
    start: Optional[str] = Query(None, description="Start time in ISO 8601 format"),
    end: Optional[str] = Query(None, description="End time in ISO 8601 format"),
    limit: Optional[int] = Query(25, ge=1, le=25, description="Maximum number of recoveries to return"),
    nextToken: Optional[str] = Query(None, alias="nextToken", description="Pagination token"),
    current_user: User = Depends(get_current_user),
):
    """
    Get user's recovery data from Whoop API.

    This endpoint proxies the Whoop API recovery collection endpoint, retrieving
    recovery data for the specified user. The requesting user must be either the
    target user or have admin privileges.

    This implements the security best practice of keeping user WHOOP tokens within
    the API boundary - the evaluator service or other clients request recovery data
    from this endpoint rather than handling user tokens directly.
    """
    try:
        from config import get_settings

        settings = get_settings()

        # Get target user from database
        db: Session
        for db in get_db():
            target_user = db.get(UserModel, user_id)
            if not target_user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )

            # Authorization: user can access their own data, or admin can access any
            if current_user.id != target_user.id and current_user.id != settings.admin_id and current_user.username != "evaluator-service":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied. You can only access your own recovery data."
                )

            # Check Whoop connection
            if not target_user.whoop_connected:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User does not have an active Whoop connection"
                )

            if not target_user.whoop_access_token:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User Whoop access token not available"
                )

            # Check if token is expired and refresh if needed
            access_token = target_user.whoop_access_token
            if target_user.whoop_token_expires_at and (target_user.whoop_token_expires_at.replace(tzinfo=timezone.utc) if target_user.whoop_token_expires_at.tzinfo is None else target_user.whoop_token_expires_at.astimezone(tz=timezone.utc)) <= datetime.now(tz=timezone.utc):
                if target_user.whoop_refresh_token:
                    try:
                        # Refresh the token
                        token_data = await whoop_oauth.refresh_access_token(target_user.whoop_refresh_token)

                        # Update user with new tokens
                        target_user.whoop_access_token = token_data["access_token"]
                        if "refresh_token" in token_data:
                            target_user.whoop_refresh_token = token_data["refresh_token"]
                        target_user.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(
                            seconds=token_data.get("expires_in", 3600)
                        )
                        target_user.updated_at = datetime.now(timezone.utc)
                        db.add(target_user)
                        db.commit()
                        db.refresh(target_user)

                        access_token = target_user.whoop_access_token

                    except AuthenticationError:
                        # Mark user as disconnected if refresh fails
                        target_user.whoop_connected = False
                        target_user.whoop_access_token = None
                        target_user.whoop_refresh_token = None
                        target_user.whoop_token_expires_at = None
                        target_user.updated_at = datetime.now(timezone.utc)
                        db.add(target_user)
                        db.commit()

                        raise HTTPException(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Whoop token expired and refresh failed. Please reconnect your Whoop device."
                        )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Whoop token expired and no refresh token available"
                    )

            # Fetch recovery data from Whoop API
            try:
                from whoop_client import RecoveryApi, Configuration
                from whoop_client.api_client import ApiClient

                # Configure API client with user's access token
                configuration = Configuration(host=whoop_oauth.base_url)
                configuration.access_token = access_token
                api_client = ApiClient(configuration)

                # Create RecoveryApi instance
                recovery_api = RecoveryApi(api_client)

                # Set default time range if not provided (last 7 days)
                if not start:
                    start = datetime.now(tz=timezone.utc) - timedelta(days=7)
                else:
                    start = parser.isoparse(start)

                if not end:
                    end = datetime.now(tz=timezone.utc)
                else:
                    end = parser.isoparse(end)

                # Fetch recoveries from Whoop API
                recovery_collection = await recovery_api.get_recovery_collection(
                    start=start,
                    end=end,
                    limit=limit,
                    next_token=nextToken
                )

                # Convert to dict and return
                return recovery_collection.to_dict()

            except Exception as e:
                # Handle Whoop API errors
                error_msg = str(e)
                if "401" in error_msg or "Unauthorized" in error_msg:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail=f"Whoop API authentication failed: {error_msg}"
                    )
                elif "403" in error_msg or "Forbidden" in error_msg:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Whoop API access forbidden: {error_msg}"
                    )
                elif "429" in error_msg or "rate limit" in error_msg.lower():
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Whoop API rate limit exceeded. Please try again later."
                    )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"Failed to fetch recovery data from Whoop: {error_msg}"
                    )

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get user recovery data: {str(e)}"
        )


@router.get("/{user_id}/sleep")
@limiter.limit("30/minute")
async def get_user_sleep(
    request: Request,
    user_id: int,
    start: Optional[str] = Query(None, description="Start time in ISO 8601 format"),
    end: Optional[str] = Query(None, description="End time in ISO 8601 format"),
    limit: Optional[int] = Query(25, ge=1, le=25, description="Maximum number of sleep records to return"),
    nextToken: Optional[str] = Query(None, alias="nextToken", description="Pagination token"),
    current_user: User = Depends(get_current_user),
):
    """
    Get user's sleep data from Whoop API.

    This endpoint proxies the Whoop API sleep collection endpoint, retrieving
    sleep data for the specified user. The requesting user must be either the
    target user or have admin privileges.

    This implements the security best practice of keeping user WHOOP tokens within
    the API boundary - the evaluator service or other clients request sleep data
    from this endpoint rather than handling user tokens directly.
    """
    try:
        from config import get_settings

        settings = get_settings()

        # Get target user from database
        db: Session
        for db in get_db():
            target_user = db.get(UserModel, user_id)
            if not target_user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )

            # Authorization: user can access their own data, or admin can access any
            if current_user.id != target_user.id and current_user.id != settings.admin_id and current_user.username != "evaluator-service":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied. You can only access your own sleep data."
                )

            # Check Whoop connection
            if not target_user.whoop_connected:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User does not have an active Whoop connection"
                )

            if not target_user.whoop_access_token:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User Whoop access token not available"
                )

            # Check if token is expired and refresh if needed
            access_token = target_user.whoop_access_token
            if target_user.whoop_token_expires_at and (target_user.whoop_token_expires_at.replace(tzinfo=timezone.utc) if target_user.whoop_token_expires_at.tzinfo is None else target_user.whoop_token_expires_at.astimezone(tz=timezone.utc)) <= datetime.now(tz=timezone.utc):
                if target_user.whoop_refresh_token:
                    try:
                        # Refresh the token
                        token_data = await whoop_oauth.refresh_access_token(target_user.whoop_refresh_token)

                        # Update user with new tokens
                        target_user.whoop_access_token = token_data["access_token"]
                        if "refresh_token" in token_data:
                            target_user.whoop_refresh_token = token_data["refresh_token"]
                        target_user.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(
                            seconds=token_data.get("expires_in", 3600)
                        )
                        target_user.updated_at = datetime.now(timezone.utc)
                        db.add(target_user)
                        db.commit()
                        db.refresh(target_user)

                        access_token = target_user.whoop_access_token

                    except AuthenticationError:
                        # Mark user as disconnected if refresh fails
                        target_user.whoop_connected = False
                        target_user.whoop_access_token = None
                        target_user.whoop_refresh_token = None
                        target_user.whoop_token_expires_at = None
                        target_user.updated_at = datetime.now(timezone.utc)
                        db.add(target_user)
                        db.commit()

                        raise HTTPException(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Whoop token expired and refresh failed. Please reconnect your Whoop device."
                        )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Whoop token expired and no refresh token available"
                    )

            # Fetch sleep data from Whoop API
            try:
                from whoop_client import SleepApi, Configuration
                from whoop_client.api_client import ApiClient

                # Configure API client with user's access token
                configuration = Configuration(host=whoop_oauth.base_url)
                configuration.access_token = access_token
                api_client = ApiClient(configuration)

                # Create SleepApi instance
                sleep_api = SleepApi(api_client)

                # Set default time range if not provided (last 7 days)
                if not start:
                    start = datetime.now(tz=timezone.utc) - timedelta(days=7)
                else:
                    start = parser.isoparse(start)

                if not end:
                    end = datetime.now(tz=timezone.utc)
                else:
                    end = parser.isoparse(end)

                # Fetch sleep records from Whoop API
                sleep_collection = await sleep_api.get_sleep_collection(
                    start=start,
                    end=end,
                    limit=limit,
                    next_token=nextToken
                )

                # Convert to dict and return
                return sleep_collection.to_dict()

            except Exception as e:
                # Handle Whoop API errors
                error_msg = str(e)
                if "401" in error_msg or "Unauthorized" in error_msg:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail=f"Whoop API authentication failed: {error_msg}"
                    )
                elif "403" in error_msg or "Forbidden" in error_msg:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Whoop API access forbidden: {error_msg}"
                    )
                elif "429" in error_msg or "rate limit" in error_msg.lower():
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Whoop API rate limit exceeded. Please try again later."
                    )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"Failed to fetch sleep data from Whoop: {error_msg}"
                    )

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get user sleep data: {str(e)}"
        )
