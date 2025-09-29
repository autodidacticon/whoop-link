"""
Pydantic schemas for the fitness pledge API.
"""
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field, EmailStr, ConfigDict, field_serializer
from db.models import EvaluationCriterion, PledgeStatus


# Authentication Schemas
class AuthResponse(BaseModel):
    """Authentication response schema."""
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiration time in seconds")
    user: "User" = Field(..., description="User information")


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema."""
    refresh_token: str = Field(..., description="JWT refresh token")


# User Schemas
class UserBase(BaseModel):
    """Base user schema."""
    username: str = Field(..., min_length=3, max_length=50, description="Username")
    email: EmailStr = Field(..., description="User email")


class UserCreate(UserBase):
    """User creation schema."""
    pass


class UserUpdate(BaseModel):
    """User update schema."""
    username: Optional[str] = Field(None, min_length=3, max_length=50, description="Username")
    email: Optional[EmailStr] = Field(None, description="User email")


class User(UserBase):
    """User schema."""
    id: int = Field(..., description="User ID")
    whoop_user_id: Optional[str] = Field(None, description="Whoop user ID")
    whoop_connected: bool = Field(..., description="Whether Whoop device is connected")
    created_at: datetime = Field(..., description="User creation timestamp")
    updated_at: datetime = Field(..., description="User last update timestamp")

    model_config = ConfigDict(from_attributes=True)
    
    @field_serializer('created_at', 'updated_at')
    def serialize_datetime(self, value: datetime) -> str:
        """Serialize datetime to ISO format."""
        return value.isoformat()


class UserPledgeStats(BaseModel):
    """User pledge statistics schema."""
    total_pledges: int = Field(..., description="Total number of pledges created")
    completed_pledges: int = Field(..., description="Number of completed pledges")
    failed_pledges: int = Field(..., description="Number of failed pledges")
    active_pledges: int = Field(..., description="Number of active pledges")
    completion_rate: float = Field(..., ge=0, le=1, description="Pledge completion rate (0-1)")
    total_amount_pledged: Decimal = Field(..., description="Total amount pledged in USD")
    total_amount_lost: Decimal = Field(..., description="Total amount lost due to failed pledges")


class UserDetail(User):
    """User detail schema with statistics."""
    pledge_stats: UserPledgeStats = Field(..., description="User pledge statistics")


# Pledge Schemas
class PledgeBase(BaseModel):
    """Base pledge schema."""
    amount: Decimal = Field(..., ge=0.01, le=10000, description="Pledge amount in USD")
    task_description: str = Field(..., min_length=10, max_length=500, description="Description of the fitness task")
    evaluation_criterion: EvaluationCriterion = Field(..., description="Type of evaluation criterion")
    target_value: float = Field(..., ge=0.01, description="Target value for the evaluation criterion")
    target_unit: str = Field(..., description="Unit of measurement for target value")
    deadline: datetime = Field(..., description="Pledge deadline")
    
    @field_serializer('deadline')
    def serialize_datetime(self, value: datetime) -> str:
        """Serialize datetime to ISO format."""
        return value.isoformat()


class PledgeCreate(PledgeBase):
    """Pledge creation schema."""
    pass


class PledgeUpdate(BaseModel):
    """Pledge update schema."""
    task_description: Optional[str] = Field(None, min_length=10, max_length=500, description="Description of the fitness task")
    target_value: Optional[float] = Field(None, ge=0.01, description="Target value for the evaluation criterion")
    target_unit: Optional[str] = Field(None, description="Unit of measurement for target value")
    deadline: Optional[datetime] = Field(None, description="Pledge deadline")
    
    @field_serializer('deadline')
    def serialize_datetime(self, value: datetime) -> str:
        """Serialize datetime to ISO format."""
        return value.isoformat()


class Pledge(PledgeBase):
    """Pledge schema."""
    id: int = Field(..., description="Pledge ID")
    user_id: int = Field(..., description="User ID who created the pledge")
    status: PledgeStatus = Field(..., description="Current pledge status")
    created_at: datetime = Field(..., description="Pledge creation timestamp")
    updated_at: datetime = Field(..., description="Pledge last update timestamp")

    model_config = ConfigDict(from_attributes=True)
    
    @field_serializer('created_at', 'updated_at')
    def serialize_datetime(self, value: datetime) -> str:
        """Serialize datetime to ISO format."""
        return value.isoformat()


class PledgeEvaluation(BaseModel):
    """Pledge evaluation schema."""
    id: int = Field(..., description="Evaluation ID")
    pledge_id: int = Field(..., description="Pledge ID")
    evaluated_at: datetime = Field(..., description="Evaluation timestamp")
    result: str = Field(..., description="Evaluation result")
    actual_value: Optional[float] = Field(None, description="Actual value achieved")
    actual_unit: Optional[str] = Field(None, description="Unit of actual value")
    notes: Optional[str] = Field(None, description="Evaluation notes")
    created_at: datetime = Field(..., description="Evaluation creation timestamp")

    model_config = ConfigDict(from_attributes=True)
    
    @field_serializer('evaluated_at', 'created_at')
    def serialize_datetime(self, value: datetime) -> str:
        """Serialize datetime to ISO format."""
        return value.isoformat()


class PledgeEvaluationResult(BaseModel):
    """Pledge evaluation result schema."""
    result: str = Field(..., description="Evaluation result")
    actual_value: float = Field(..., description="Actual value achieved")
    actual_unit: str = Field(..., description="Unit of actual value")
    notes: Optional[str] = Field(None, description="Evaluation notes")
    evaluated_at: datetime = Field(..., description="Evaluation timestamp")
    
    @field_serializer('evaluated_at')
    def serialize_datetime(self, value: datetime) -> str:
        """Serialize datetime to ISO format."""
        return value.isoformat()


class PledgeDetail(Pledge):
    """Pledge detail schema with related data."""
    user: User = Field(..., description="User who created the pledge")
    evaluations: List[PledgeEvaluation] = Field(default=[], description="Pledge evaluations")
    whoop_data: Optional[dict] = Field(None, description="Related Whoop data")

# Response Schemas
class PaginationInfo(BaseModel):
    """Pagination information schema."""
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Number of items per page")
    total: int = Field(..., description="Total number of items")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_prev: bool = Field(..., description="Whether there is a previous page")


class UserListResponse(BaseModel):
    """User list response schema."""
    users: List[UserDetail] = Field(..., description="List of users")
    pagination: PaginationInfo = Field(..., description="Pagination information")


class PledgeListResponse(BaseModel):
    """Pledge list response schema."""
    pledges: List[Pledge] = Field(..., description="List of pledges")
    pagination: PaginationInfo = Field(..., description="Pagination information")


class HealthResponse(BaseModel):
    """Health response schema."""
    status: str = Field(..., description="API health status")
    timestamp: datetime = Field(..., description="Health check timestamp")
    services: Optional[dict] = Field(None, description="Individual service health status")

    @field_serializer('timestamp')
    def serialize_datetime(self, value: datetime) -> str:
        """Serialize datetime to ISO format."""
        return value.isoformat()


# Update forward references
AuthResponse.model_rebuild()
PledgeDetail.model_rebuild()
