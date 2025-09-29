"""
Pledge routes for the fitness pledge API.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status

from auth import get_current_user, require_whoop_connection
from database import get_db
from db.models import User, Pledge as PledgeModel
from db.models import EvaluationCriterion, PledgeStatus
from exceptions import NotFoundError, AuthorizationError, ConflictError
from schemas import (
    Pledge, PledgeCreate, PledgeDetail, PledgeListResponse, PledgeUpdate,
    PaginationInfo, SuccessResponse, User as UserSchema
)

router = APIRouter(prefix="/pledges", tags=["Pledges"])


@router.get("", response_model=PledgeListResponse)
async def list_pledges(
    page: int = Query(1, ge=1, description="Page number for pagination"),
    limit: int = Query(20, ge=1, le=100, description="Number of pledges per page"),
    status: Optional[PledgeStatus] = Query(None, description="Filter by pledge status"),
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    evaluation_criterion: Optional[EvaluationCriterion] = Query(None, description="Filter by evaluation criterion"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    sort_order: str = Query("desc", description="Sort order"),
    current_user: User = Depends(get_current_user),
    request=None
):
    """List pledges."""
    try:
        from sqlmodel import Session, select
        from sqlalchemy import func
        from datetime import datetime
        
        db: Session
        for db in get_db():
            # Build query
            stmt = select(PledgeModel)
            
            # Apply filters
            if status:
                stmt = stmt.where(PledgeModel.status == status)
            if user_id:
                stmt = stmt.where(PledgeModel.user_id == user_id)
            if evaluation_criterion:
                stmt = stmt.where(PledgeModel.evaluation_criterion == evaluation_criterion)
            
            # Authorization: Users can only see their own pledges unless they're admin
            # For now, restrict to own pledges only
            stmt = stmt.where(PledgeModel.user_id == current_user.id)
            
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
            
            # Convert to response format
            pledge_list = []
            for pledge in pledges:
                pledge_list.append(Pledge(
                    id=pledge.id,
                    user_id=pledge.user_id,
                    amount=pledge.amount,
                    task_description=pledge.task,
                    evaluation_criterion=pledge.evaluation_criterion,
                    target_value=5.0,  # Default target value
                    target_unit="km",  # Default target unit
                    deadline=pledge.deadline,
                    status=pledge.status,
                    created_at=pledge.created_at,
                    updated_at=pledge.updated_at
                ))
            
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
        # Re-raise HTTPExceptions without modification
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list pledges: {str(e)}"
        )


@router.post("", response_model=Pledge, status_code=201)
async def create_pledge(
    pledge_data: PledgeCreate,
    current_user: User = Depends(require_whoop_connection),
    request=None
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
            # Create pledge in database
            new_pledge = PledgeModel(
                user_id=current_user.id,
                amount=pledge_data.amount,
                task=pledge_data.task_description,
                evaluation_criterion=pledge_data.evaluation_criterion,
                deadline=pledge_data.deadline,
                status=PledgeStatus.active
            )
            
            db.add(new_pledge)
            db.commit()
            db.refresh(new_pledge)
            
            # Convert to response format
            return Pledge(
                id=new_pledge.id,
                user_id=new_pledge.user_id,
                amount=new_pledge.amount,
                task_description=new_pledge.task,
                evaluation_criterion=new_pledge.evaluation_criterion,
                target_value=pledge_data.target_value,
                target_unit=pledge_data.target_unit,
                deadline=new_pledge.deadline,
                status=new_pledge.status,
                created_at=new_pledge.created_at,
                updated_at=new_pledge.updated_at
            )
        
    except HTTPException:
        # Re-raise HTTPExceptions without modification
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create pledge: {str(e)}"
        )


@router.get("/{pledge_id}", response_model=PledgeDetail)
async def get_pledge_by_id(
    pledge_id: int,
    current_user: User = Depends(get_current_user),
    request=None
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
            
            # Authorization: Users can only access their own pledges
            if pledge.user_id != current_user.id:
                raise AuthorizationError("Access denied")
            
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
                    "actual_value": None,  # TODO: Add actual_value to model
                    "actual_unit": None,   # TODO: Add actual_unit to model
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
                target_value=5.0,  # Default target value
                target_unit="km",  # Default target unit
                deadline=pledge.deadline,
                status=pledge.status,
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
                whoop_data=None  # TODO: Implement Whoop data integration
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
        # Re-raise HTTPExceptions without modification
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get pledge: {str(e)}"
        )


@router.put("/{pledge_id}", response_model=Pledge)
async def update_pledge(
    pledge_id: int,
    pledge_update: PledgeUpdate,
    current_user: User = Depends(get_current_user),
    request=None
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
                # TODO: Add target_value to model
                pass
            if pledge_update.target_unit is not None:
                # TODO: Add target_unit to model
                pass
            if pledge_update.deadline is not None:
                pledge.deadline = pledge_update.deadline
            
            # Update timestamp
            from datetime import timezone
            pledge.updated_at = datetime.now(timezone.utc)
            
            db.add(pledge)
            db.commit()
            db.refresh(pledge)
            
            # Convert to response format
            return Pledge(
                id=pledge.id,
                user_id=pledge.user_id,
                amount=pledge.amount,
                task_description=pledge.task,
                evaluation_criterion=pledge.evaluation_criterion,
                target_value=pledge_update.target_value or 5.0,
                target_unit=pledge_update.target_unit or "km",
                deadline=pledge.deadline,
                status=pledge.status,
                created_at=pledge.created_at,
                updated_at=pledge.updated_at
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
        # Re-raise HTTPExceptions without modification
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update pledge: {str(e)}"
        )


@router.delete("/{pledge_id}", response_model=SuccessResponse)
async def cancel_pledge(
    pledge_id: int,
    current_user: User = Depends(get_current_user),
    request=None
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
        # Re-raise HTTPExceptions without modification
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to cancel pledge: {str(e)}"
        )
