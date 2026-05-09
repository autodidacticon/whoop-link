"""Fitness data endpoints for WHOOP Mock Service."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query

from app.data_generator import generate_cycles, generate_recoveries, generate_workouts
from app.fixture_loader import fixture_loader
from app.models import Cycle, CycleCollection, Recovery, RecoveryCollection, Workout, WorkoutCollection
from app.routers.user import get_current_user_id

router = APIRouter(prefix="/v1", tags=["fitness"])

# v2 alias router - the WHOOP API v2 uses /v2/activity/* paths
# The generated whoop-client calls these paths
router_v2 = APIRouter(prefix="/v2/activity", tags=["fitness-v2"])


@router.get("/cycle", response_model=CycleCollection)
async def get_cycles(
    user_id: int = Depends(get_current_user_id),
    start: datetime | None = Query(None, description="Start date for filtering"),
    end: datetime | None = Query(None, description="End date for filtering"),
    limit: int = Query(25, ge=1, le=50, description="Number of records to return"),
    nextToken: str | None = Query(None, description="Token for pagination"),
):
    """
    Get physiological cycles.

    Returns mock cycle data for the authenticated user.
    Can be customized via fixtures/cycles.json fixture file.
    """
    # Use current time if end not specified
    end_date = end or datetime.now(timezone.utc)

    # Load from fixture or generate
    cycles_data = fixture_loader.load_or_generate(
        "cycles", generate_cycles, user_id, end_date, count=50
    )

    # Convert fixture data to Cycle objects if needed
    if isinstance(cycles_data, dict) and "records" in cycles_data:
        cycles = [Cycle(**c) if isinstance(c, dict) else c for c in cycles_data["records"]]
    elif isinstance(cycles_data, list):
        cycles = [Cycle(**c) if isinstance(c, dict) else c for c in cycles_data]
    else:
        cycles = cycles_data

    # Filter by start date if provided
    if start:
        cycles = [c for c in cycles if c.start >= start]

    # Apply pagination
    offset = int(nextToken) if nextToken else 0
    paginated = cycles[offset : offset + limit]
    next_offset = offset + limit if offset + limit < len(cycles) else None

    return CycleCollection(
        records=paginated,
        next_token=str(next_offset) if next_offset is not None else None,
    )


@router.get("/recovery", response_model=RecoveryCollection)
async def get_recoveries(
    user_id: int = Depends(get_current_user_id),
    start: datetime | None = Query(None, description="Start date for filtering"),
    end: datetime | None = Query(None, description="End date for filtering"),
    limit: int = Query(25, ge=1, le=50, description="Number of records to return"),
    nextToken: str | None = Query(None, description="Token for pagination"),
):
    """
    Get recovery data.

    Returns mock recovery data for the authenticated user.
    Can be customized via fixtures/recoveries.json fixture file.
    """
    # Use current time if end not specified
    end_date = end or datetime.now(timezone.utc)

    # Load from fixture or generate
    recoveries_data = fixture_loader.load_or_generate(
        "recoveries", generate_recoveries, user_id, end_date, count=50
    )

    # Convert fixture data to Recovery objects if needed
    if isinstance(recoveries_data, dict) and "records" in recoveries_data:
        recoveries = [Recovery(**r) if isinstance(r, dict) else r for r in recoveries_data["records"]]
    elif isinstance(recoveries_data, list):
        recoveries = [Recovery(**r) if isinstance(r, dict) else r for r in recoveries_data]
    else:
        recoveries = recoveries_data

    # Filter by created_at if start provided
    if start:
        recoveries = [r for r in recoveries if r.created_at >= start]

    # Apply pagination
    offset = int(nextToken) if nextToken else 0
    paginated = recoveries[offset : offset + limit]
    next_offset = offset + limit if offset + limit < len(recoveries) else None

    return RecoveryCollection(
        records=paginated,
        next_token=str(next_offset) if next_offset is not None else None,
    )


@router.get("/workout", response_model=WorkoutCollection)
async def get_workouts(
    user_id: int = Depends(get_current_user_id),
    start: datetime | None = Query(None, description="Start date for filtering"),
    end: datetime | None = Query(None, description="End date for filtering"),
    limit: int = Query(25, ge=1, le=50, description="Number of records to return"),
    nextToken: str | None = Query(None, description="Token for pagination"),
):
    """
    Get workout data.

    Returns mock workout data for the authenticated user.
    Can be customized via fixtures/workouts.json fixture file.
    """
    # Use current time if end not specified
    end_date = end or datetime.now(timezone.utc)

    # Load from fixture or generate
    workouts_data = fixture_loader.load_or_generate(
        "workouts", generate_workouts, user_id, end_date, count=50
    )

    # Convert fixture data to Workout objects if needed
    if isinstance(workouts_data, dict) and "records" in workouts_data:
        workouts = [Workout(**w) if isinstance(w, dict) else w for w in workouts_data["records"]]
    elif isinstance(workouts_data, list):
        workouts = [Workout(**w) if isinstance(w, dict) else w for w in workouts_data]
    else:
        workouts = workouts_data

    # Filter by start date if provided
    if start:
        workouts = [w for w in workouts if w.start >= start]

    # Apply pagination
    offset = int(nextToken) if nextToken else 0
    paginated = workouts[offset : offset + limit]
    next_offset = offset + limit if offset + limit < len(workouts) else None

    return WorkoutCollection(
        records=paginated,
        next_token=str(next_offset) if next_offset is not None else None,
    )


# v2 aliases - reuse the same handlers under /v2/activity/* paths
router_v2.get("/workout", response_model=WorkoutCollection)(get_workouts)
router_v2.get("/cycle", response_model=CycleCollection)(get_cycles)
router_v2.get("/recovery", response_model=RecoveryCollection)(get_recoveries)
