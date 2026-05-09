"""
Pledge routes for the fitness pledge API.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from auth import get_current_user, require_whoop_connection, is_admin
from config import get_settings
from database import get_db
from db.models import PledgeStatus, EvaluationPreset
from db.models import User, Pledge as PledgeModel
from exceptions import NotFoundError, AuthorizationError
from middleware import limiter
from schemas import (
    Pledge, PledgeCreate, PledgeDetail, PledgeListResponse, PledgeUpdate, PledgeStatusUpdate,
    PaginationInfo, SuccessResponse, User as UserSchema,
    EvaluationPreset as EvaluationPresetSchema, EvaluationPresetList
)

router = APIRouter(prefix="/pledges", tags=["Pledges"])


@router.get("/evaluation-presets", response_model=EvaluationPresetList)
@limiter.limit("100/minute")
async def list_evaluation_presets(request: Request):
    """List all active evaluation presets. No authentication required."""
    from sqlmodel import Session, select

    for db in get_db():
        stmt = (
            select(EvaluationPreset)
            .where(EvaluationPreset.active == True)
            .order_by(EvaluationPreset.sort_order)
        )
        presets = db.exec(stmt).all()
        return EvaluationPresetList(
            presets=[EvaluationPresetSchema.model_validate(p) for p in presets]
        )


@router.get("/public", response_model=PledgeListResponse)
@limiter.limit("100/minute")
async def list_public_pledges(
    request: Request,
    page: int = Query(1, ge=1, description="Page number for pagination"),
    limit: int = Query(20, ge=1, le=100, description="Number of pledges per page"),
    status: Optional[PledgeStatus] = Query(None, description="Filter by pledge status"),
    evaluation_criterion: Optional[str] = Query(None, description="Filter by evaluation criterion"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    sort_order: str = Query("desc", description="Sort order"),
):
    """List all pledges publicly. No authentication required."""
    try:
        from sqlmodel import Session, select
        from sqlalchemy import func

        db: Session
        for db in get_db():
            stmt = select(PledgeModel).where(PledgeModel.is_public == True)

            if status:
                stmt = stmt.where(PledgeModel.status == status)
            if evaluation_criterion:
                stmt = stmt.where(PledgeModel.evaluation_criterion == evaluation_criterion)

            sort_map = {
                "id": PledgeModel.id,
                "amount": PledgeModel.amount,
                "deadline": PledgeModel.deadline,
                "status": PledgeModel.status,
                "created_at": PledgeModel.created_at,
                "updated_at": PledgeModel.updated_at,
            }
            sort_col = sort_map.get(sort_by, PledgeModel.created_at)
            if sort_order.lower() == "asc":
                stmt = stmt.order_by(sort_col.asc())
            else:
                stmt = stmt.order_by(sort_col.desc())

            count_stmt = select(func.count()).select_from(stmt.subquery())
            total = db.exec(count_stmt).one()

            offset = (page - 1) * limit
            stmt = stmt.offset(offset).limit(limit)
            pledges = db.exec(stmt).all()

            pledge_list = _pledges_to_response(pledges)

            pages = (total + limit - 1) // limit if limit else 1
            pagination = PaginationInfo(
                page=page,
                limit=limit,
                total=total,
                pages=pages,
                has_next=page < pages,
                has_prev=page > 1
            )

            return PledgeListResponse(pledges=pledge_list, pagination=pagination)

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list pledges: {str(e)}"
        )


@router.get("", response_model=PledgeListResponse)
@limiter.limit("100/minute")
async def list_pledges(
    request: Request,
    page: int = Query(1, ge=1, description="Page number for pagination"),
    limit: int = Query(20, ge=1, le=100, description="Number of pledges per page"),
    status: Optional[PledgeStatus] = Query(None, description="Filter by pledge status"),
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    evaluation_criterion: Optional[str] = Query(None, description="Filter by evaluation criterion"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    sort_order: str = Query("desc", description="Sort order"),
    current_user: User = Depends(get_current_user)
):
    """List pledges for the authenticated user."""
    try:
        from sqlmodel import Session, select
        from sqlalchemy import func
        from datetime import datetime

        db: Session
        for db in get_db():
            # Admins and the evaluator service can see all pledges
            if current_user.id == get_settings().admin_id or current_user.username == "evaluator-service":
                stmt = select(PledgeModel)
            else:
                # Build query - filter by current user
                stmt = select(PledgeModel).where(PledgeModel.user_id == current_user.id)

            # Apply filters
            if user_id:
                stmt = stmt.where(PledgeModel.user_id == user_id)
            if status:
                stmt = stmt.where(PledgeModel.status == status)
            if evaluation_criterion:
                stmt = stmt.where(PledgeModel.evaluation_criterion == evaluation_criterion)

            # Apply sorting
            sort_map = {
                "id": PledgeModel.id,
                "amount": PledgeModel.amount,
                "deadline": PledgeModel.deadline,
                "status": PledgeModel.status,
                "created_at": PledgeModel.created_at,
                "updated_at": PledgeModel.updated_at,
            }
            sort_col = sort_map.get(sort_by, PledgeModel.created_at)
            if sort_order.lower() == "asc":
                stmt = stmt.order_by(sort_col.asc())
            else:
                stmt = stmt.order_by(sort_col.desc())

            # Count total
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total = db.exec(count_stmt).one()

            # Apply pagination
            offset = (page - 1) * limit
            stmt = stmt.offset(offset).limit(limit)
            pledges = db.exec(stmt).all()

            pledge_list = _pledges_to_response(pledges)

            # Calculate pagination info
            pages = (total + limit - 1) // limit if limit else 1
            pagination = PaginationInfo(
                page=page,
                limit=limit,
                total=total,
                pages=pages,
                has_next=page < pages,
                has_prev=page > 1
            )

            return PledgeListResponse(pledges=pledge_list, pagination=pagination)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list pledges: {str(e)}"
        )


@router.post("", response_model=Pledge, status_code=201)
@limiter.limit("20/minute")
async def create_pledge(
    request: Request,
    pledge_data: PledgeCreate,
    current_user: User = Depends(require_whoop_connection)
):
    """Create a new pledge."""
    try:
        from sqlmodel import Session
        from datetime import datetime, timedelta

        # Validate pledge data
        from datetime import timezone
        now = datetime.now(timezone.utc)
        min_deadline = now + timedelta(hours=24)  # 24 hours from now
        max_deadline = now + timedelta(weeks=1)   # 1 week from now

        if pledge_data.deadline < min_deadline:
            raise HTTPException(
                status_code=400,
                detail="Deadline must be at least 24 hours in the future"
            )

        if pledge_data.deadline > max_deadline:
            raise HTTPException(
                status_code=400,
                detail="Deadline cannot be more than 1 week in the future"
            )

        # Validate amount
        if pledge_data.amount <= 0:
            raise HTTPException(
                status_code=400,
                detail="Pledge amount must be greater than 0"
            )

        if pledge_data.amount > 10000:
            raise HTTPException(
                status_code=400,
                detail="Pledge amount cannot exceed $10,000"
            )

        db: Session
        for db in get_db():
            # Validate evaluation_criterion exists
            preset = db.get(EvaluationPreset, pledge_data.evaluation_criterion)
            if not preset or not preset.active:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid evaluation criterion: {pledge_data.evaluation_criterion}"
                )

            # Create pledge in database
            new_pledge = PledgeModel(
                user_id=current_user.id,
                amount=pledge_data.amount,
                task=pledge_data.task_description,
                evaluation_criterion=pledge_data.evaluation_criterion,
                target_value=pledge_data.target_value,
                target_unit=pledge_data.target_unit,
                starts_at=pledge_data.starts_at,
                deadline=pledge_data.deadline,
                status=PledgeStatus.active,
                is_public=pledge_data.is_public,
            )

            db.add(new_pledge)
            db.commit()
            db.refresh(new_pledge)

            return _pledge_to_response(new_pledge)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create pledge: {str(e)}"
        )


@router.get("/{pledge_id}", response_model=PledgeDetail)
@limiter.limit("100/minute")
async def get_pledge_by_id(
    request: Request,
    pledge_id: int,
    current_user: User = Depends(get_current_user)
):
    """Get pledge by ID."""
    try:
        from sqlmodel import Session, select

        db: Session
        for db in get_db():
            # Get pledge from database
            pledge = db.get(PledgeModel, pledge_id)
            if not pledge:
                raise NotFoundError("Pledge not found")

            # Get user information
            user = db.get(User, pledge.user_id)
            if not user:
                raise NotFoundError("User not found")

            # Get evaluations for this pledge
            from db.models import PledgeEvaluation
            evaluations = db.exec(
                select(PledgeEvaluation).where(PledgeEvaluation.pledge_id == pledge_id)
            ).all()

            # Convert evaluations to response format
            evaluation_list = []
            for eval in evaluations:
                evaluation_list.append({
                    "id": eval.id,
                    "pledge_id": eval.pledge_id,
                    "evaluated_at": eval.evaluated_at,
                    "result": "completed" if eval.completed else "failed",
                    "actual_value": eval.actual_value,
                    "actual_unit": eval.actual_unit,
                    "notes": eval.notes,
                    "created_at": eval.created_at
                })

            # Convert to response format
            return PledgeDetail(
                id=pledge.id,
                user_id=pledge.user_id,
                amount=pledge.amount,
                task_description=pledge.task,
                evaluation_criterion=pledge.evaluation_criterion,
                target_value=pledge.target_value,
                target_unit=pledge.target_unit,
                starts_at=pledge.starts_at,
                deadline=pledge.deadline,
                status=pledge.status,
                is_public=pledge.is_public,
                created_at=pledge.created_at,
                updated_at=pledge.updated_at,
                user=UserSchema(
                    id=user.id,
                    username=user.username,
                    email=user.email,
                    whoop_user_id=user.whoop_user_id,
                    whoop_connected=user.whoop_connected,
                    created_at=user.created_at,
                    updated_at=user.updated_at
                ),
                evaluations=evaluation_list,
                whoop_data=None
            )

    except NotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Pledge not found"
        )
    except AuthorizationError:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get pledge: {str(e)}"
        )


@router.put("/{pledge_id}", response_model=Pledge)
@limiter.limit("30/minute")
async def update_pledge(
    request: Request,
    pledge_id: int,
    pledge_update: PledgeUpdate,
    current_user: User = Depends(get_current_user),
):
    """Update pledge."""
    try:
        from sqlmodel import Session
        from datetime import datetime, timedelta

        db: Session
        for db in get_db():
            # Get pledge from database
            pledge = db.get(PledgeModel, pledge_id)
            if not pledge:
                raise NotFoundError("Pledge not found")

            # Check ownership
            if pledge.user_id != current_user.id:
                raise AuthorizationError("Access denied")

            # Check status - only active pledges can be updated
            if pledge.status != PledgeStatus.active:
                raise HTTPException(
                    status_code=400,
                    detail="Only active pledges can be updated"
                )

            # Validate update data
            if pledge_update.deadline:
                from datetime import timezone
                now = datetime.now(timezone.utc)
                min_deadline = now + timedelta(hours=24)
                max_deadline = now + timedelta(weeks=1)

                if pledge_update.deadline < min_deadline:
                    raise HTTPException(
                        status_code=400,
                        detail="Deadline must be at least 24 hours in the future"
                    )

                if pledge_update.deadline > max_deadline:
                    raise HTTPException(
                        status_code=400,
                        detail="Deadline cannot be more than 1 week in the future"
                    )

            # Update pledge fields
            if pledge_update.task_description is not None:
                pledge.task = pledge_update.task_description
            if pledge_update.target_value is not None:
                pledge.target_value = pledge_update.target_value
            if pledge_update.target_unit is not None:
                pledge.target_unit = pledge_update.target_unit
            if pledge_update.deadline is not None:
                pledge.deadline = pledge_update.deadline

            # Update timestamp
            from datetime import timezone
            pledge.updated_at = datetime.now(timezone.utc)

            db.add(pledge)
            db.commit()
            db.refresh(pledge)

            return _pledge_to_response(pledge)

    except NotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Pledge not found"
        )
    except AuthorizationError:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update pledge: {str(e)}"
        )


@router.delete("/{pledge_id}", response_model=SuccessResponse)
@limiter.limit("20/minute")
async def cancel_pledge(
    request: Request,
    pledge_id: int,
    current_user: User = Depends(get_current_user),
):
    """Cancel pledge."""
    try:
        from sqlmodel import Session
        from datetime import datetime

        db: Session
        for db in get_db():
            # Get pledge from database
            pledge = db.get(PledgeModel, pledge_id)
            if not pledge:
                raise NotFoundError("Pledge not found")

            # Check ownership
            if pledge.user_id != current_user.id:
                raise AuthorizationError("Access denied")

            # Check status - only active pledges can be cancelled
            if pledge.status != PledgeStatus.active:
                raise HTTPException(
                    status_code=400,
                    detail="Only active pledges can be cancelled"
                )

            # Update pledge status to cancelled
            from datetime import timezone
            pledge.status = PledgeStatus.cancelled
            pledge.updated_at = datetime.now(timezone.utc)

            db.add(pledge)
            db.commit()

            return SuccessResponse(
                success=True,
                message="Pledge cancelled successfully"
            )

    except NotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Pledge not found"
        )
    except AuthorizationError:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to cancel pledge: {str(e)}"
        )


@router.patch("/{pledge_id}", response_model=Pledge)
@limiter.limit("30/minute")
async def patch_pledge(
    request: Request,
    pledge_id: int,
    status_update: PledgeStatusUpdate,
    current_user: User = Depends(get_current_user),
):
    """Partially update pledge. Status changes require admin privileges."""
    try:
        from sqlmodel import Session

        db: Session
        for db in get_db():
            # Get pledge from database
            pledge = db.get(PledgeModel, pledge_id)
            if not pledge:
                raise NotFoundError("Pledge not found")

            # Check if status is being updated - requires admin or evaluator service
            settings = get_settings()
            if current_user.id != settings.admin_id and current_user.username != "evaluator-service":
                raise HTTPException(
                    status_code=403,
                    detail="Admin access required to update pledge status"
                )

            # Update pledge status
            from datetime import datetime as dt, timezone
            pledge.status = status_update.status
            pledge.updated_at = dt.now(timezone.utc)

            db.add(pledge)
            db.commit()
            db.refresh(pledge)

            return _pledge_to_response(pledge)

    except NotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Pledge not found"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update pledge: {str(e)}"
        )


# -----------------------------
# Helpers
# -----------------------------

def _pledge_to_response(pledge: PledgeModel) -> Pledge:
    """Convert a Pledge ORM model to a response schema."""
    return Pledge(
        id=pledge.id,
        user_id=pledge.user_id,
        amount=pledge.amount,
        task_description=pledge.task,
        evaluation_criterion=pledge.evaluation_criterion,
        target_value=pledge.target_value,
        target_unit=pledge.target_unit,
        starts_at=pledge.starts_at,
        deadline=pledge.deadline,
        status=pledge.status,
        is_public=pledge.is_public,
        created_at=pledge.created_at,
        updated_at=pledge.updated_at
    )


def _pledges_to_response(pledges) -> list:
    """Convert a list of Pledge ORM models to response schemas."""
    return [_pledge_to_response(p) for p in pledges]
