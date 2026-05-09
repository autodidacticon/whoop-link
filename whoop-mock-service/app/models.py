"""Pydantic models for WHOOP Mock Service."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


# OAuth Models
class TokenRequest(BaseModel):
    """OAuth token request."""

    grant_type: Literal["authorization_code", "refresh_token"]
    code: str | None = None
    refresh_token: str | None = None
    client_id: str
    client_secret: str
    redirect_uri: str | None = None


class TokenResponse(BaseModel):
    """OAuth token response."""

    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    refresh_token: str
    scope: str
    user_id: int


# User Profile Models
class UserProfile(BaseModel):
    """User profile data."""

    user_id: int
    email: str
    first_name: str
    last_name: str


# Cycle Models
class CycleScore(BaseModel):
    """Cycle score data."""

    strain: float
    kilojoule: float
    average_heart_rate: int
    max_heart_rate: int


class Cycle(BaseModel):
    """Sleep/wake cycle data."""

    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    start: datetime
    end: datetime
    timezone_offset: str
    score_state: Literal["SCORED", "PENDING_SCORE", "UNSCORABLE"]
    score: CycleScore | None = None


class CycleCollection(BaseModel):
    """Collection of cycles."""

    records: list[Cycle]
    next_token: str | None = None


# Recovery Models
class RecoveryScore(BaseModel):
    """Recovery score data."""

    user_calibrating: bool
    recovery_score: float
    resting_heart_rate: int
    hrv_rmssd_milli: float
    spo2_percentage: float | None = None
    skin_temp_celsius: float | None = None


class Recovery(BaseModel):
    """Recovery data."""

    cycle_id: int
    sleep_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    score_state: Literal["SCORED", "PENDING_SCORE", "UNSCORABLE"]
    score: RecoveryScore | None = None


class RecoveryCollection(BaseModel):
    """Collection of recoveries."""

    records: list[Recovery]
    next_token: str | None = None


# Workout Models
class WorkoutScore(BaseModel):
    """Workout score data."""

    strain: float
    average_heart_rate: int
    max_heart_rate: int
    kilojoule: float
    percent_recorded: float
    distance_meter: float | None = None
    altitude_gain_meter: float | None = None
    altitude_change_meter: float | None = None
    zone_duration: dict[str, int] | None = None


class Workout(BaseModel):
    """Workout data."""

    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    start: datetime
    end: datetime
    timezone_offset: str
    sport_id: int
    score_state: Literal["SCORED", "PENDING_SCORE", "UNSCORABLE"]
    score: WorkoutScore | None = None


class WorkoutCollection(BaseModel):
    """Collection of workouts."""

    records: list[Workout]
    next_token: str | None = None


# Error Models
class ErrorResponse(BaseModel):
    """Error response."""

    error: str
    error_description: str | None = None
