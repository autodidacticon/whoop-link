"""
User routes for the fitness pledge API.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from auth import get_current_user, get_optional_current_user
from database import get_db
from db.models import User as UserModel
from exceptions import NotFoundError, AuthorizationError
from schemas import (
    User, UserDetail, UserListResponse, UserPledgeStats, UserUpdate,
    PaginationInfo, SuccessResponse
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=User)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    request=None
):
    """Get current user profile."""
    return current_user


@router.put("/me", response_model=User)
async def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    request=None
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
            user.updated_at = datetime.utcnow()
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
async def list_users(
    page: int = Query(1, ge=1, description="Page number for pagination"),
    limit: int = Query(20, ge=1, le=100, description="Number of users per page"),
    sort_by: str = Query("completion_rate", description="Field to sort by"),
    sort_order: str = Query("desc", description="Sort order"),
    search: Optional[str] = Query(None, description="Search by username or email"),
    current_user: User = Depends(get_current_user),
    request=None
):
    """List all users."""
    try:
        from sqlmodel import Session, select
        from sqlalchemy import func
        # Only accessible to authenticated users; admin checks can be added later
        db: Session
        for db in get_db():
            stmt = select(UserModel)
            if search:
                like = f"%{search}%"
                stmt = stmt.where((UserModel.username.ilike(like)) | (UserModel.email.ilike(like)))
            # Sorting: whitelist fields
            sort_map = {
                "id": UserModel.id,
                "username": UserModel.username,
                "email": UserModel.email,
                "created_at": UserModel.created_at,
                "updated_at": UserModel.updated_at,
            }
            sort_col = sort_map.get(sort_by, UserModel.created_at)
            if sort_order.lower() == "asc":
                stmt = stmt.order_by(sort_col.asc())
            else:
                stmt = stmt.order_by(sort_col.desc())
            # Count total
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total = db.exec(count_stmt).one()
            # Pagination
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
                        pledge_stats=UserPledgeStats(
                            total_pledges=0,
                            completed_pledges=0,
                            failed_pledges=0,
                            active_pledges=0,
                            completion_rate=0.0,
                            total_amount_pledged=0.0,
                            total_amount_lost=0.0,
                        ),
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
async def get_user_by_id(
    user_id: int,
    current_user: User = Depends(get_current_user),
    request=None
):
    """Get user by ID."""
    try:
        from sqlmodel import Session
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
                pledge_stats=UserPledgeStats(
                    total_pledges=0,
                    completed_pledges=0,
                    failed_pledges=0,
                    active_pledges=0,
                    completion_rate=0.0,
                    total_amount_pledged=0.0,
                    total_amount_lost=0.0,
                ),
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
