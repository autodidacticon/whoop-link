from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    pass

from sqlalchemy import Column, Enum as SAEnum, Numeric, Index, JSON, Text, ForeignKey
from sqlmodel import SQLModel, Field, Relationship


# -----------------------------
# Enumerations
# -----------------------------

class PledgeStatus(str, Enum):
    active = "active"
    completed = "completed"
    failed = "failed"
    expired = "expired"
    cancelled = "cancelled"
    paid = "paid"  # Legacy status from initial migration


# -----------------------------
# Models
# -----------------------------

class EvaluationPreset(SQLModel, table=True):
    __tablename__ = "evaluation_presets"

    id: str = Field(primary_key=True, max_length=100)
    label: str = Field(nullable=False)
    description: Optional[str] = Field(default=None)
    data_source: str = Field(nullable=False)
    sport_filter: Optional[str] = Field(default=None)
    metric: str = Field(nullable=False)
    aggregation: str = Field(default="sum", nullable=False)
    comparison: str = Field(default="gte", nullable=False)
    default_unit: str = Field(nullable=False)
    unit_type: str = Field(nullable=False)
    default_target: Optional[float] = Field(default=None)
    aggregation_threshold: Optional[float] = Field(default=None)
    step: float = Field(default=1, nullable=False)
    min_value: float = Field(default=0, nullable=False)
    sort_order: int = Field(default=0, nullable=False)
    active: bool = Field(default=True, sa_column_kwargs={"server_default": "true"}, nullable=False)


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, nullable=False, max_length=255)
    email: str = Field(index=True, nullable=False, max_length=320)

    # Whoop OAuth integration fields
    whoop_user_id: Optional[str] = Field(default=None, index=True, description="Whoop user ID")
    whoop_access_token: Optional[str] = Field(default=None, description="Encrypted/access-managed token")
    whoop_refresh_token: Optional[str] = Field(default=None, description="Encrypted/access-managed refresh token")
    whoop_token_expires_at: Optional[datetime] = Field(default=None, description="Token expiry timestamp")
    whoop_connected: bool = Field(default=False, nullable=False)

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships
    pledges: List["Pledge"] = Relationship(back_populates="user")

    __table_args__ = (
        Index("uq_users_email", "email", unique=True),
        Index("uq_users_username", "username", unique=True),
    )


class Pledge(SQLModel, table=True):
    __tablename__ = "pledges"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", nullable=False, index=True)

    amount: Decimal = Field(sa_column=Column(Numeric(10, 2), nullable=False))
    task: str = Field(nullable=False, max_length=1024, description="User provided pledge task description")

    # Target value and unit for evaluation
    target_value: float = Field(nullable=False, description="Target value for the evaluation criterion")
    target_unit: str = Field(nullable=False, max_length=50, description="Unit of measurement for target value")

    starts_at: Optional[datetime] = Field(default=None, description="Start of evaluation window (defaults to created_at)")
    deadline: datetime = Field(nullable=False, description="Deadline (UTC)")
    status: PledgeStatus = Field(
        sa_column=Column(
            SAEnum(PledgeStatus, name="pledge_status", native_enum=False, create_constraint=False),
            nullable=False,
            default=PledgeStatus.active,
        )
    )
    evaluation_criterion: str = Field(
        sa_column=Column(
            Text,
            ForeignKey("evaluation_presets.id"),
            nullable=False,
        )
    )

    is_public: bool = Field(default=True, nullable=False, description="Whether this pledge is visible to other users")

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships
    user: Optional["User"] = Relationship(back_populates="pledges")
    evaluations: List["PledgeEvaluation"] = Relationship(back_populates="pledge")

    __table_args__ = (
        Index("idx_pledges_status", "status"),
        Index("idx_pledges_evalcrit", "evaluation_criterion"),
        Index("idx_pledges_deadline", "deadline"),
        Index("idx_pledges_created_at", "created_at"),
        Index("idx_pledges_amount", "amount"),
    )


class PledgeEvaluation(SQLModel, table=True):
    __tablename__ = "pledge_evaluations"

    id: Optional[int] = Field(default=None, primary_key=True)
    pledge_id: int = Field(foreign_key="pledges.id", nullable=False, index=True)

    evaluated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    completed: bool = Field(nullable=False, description="Whether pledge considered completed at evaluation time")
    actual_value: Optional[float] = Field(default=None, description="Actual value achieved by user")
    actual_unit: Optional[str] = Field(default=None, max_length=50, description="Unit of measurement for actual value")
    notes: Optional[str] = Field(default=None, description="Optional evaluation notes")
    data_snapshot: Optional[dict] = Field(default=None, sa_column=Column(JSON), description="Optional JSON snapshot of evidence/data")

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships
    pledge: Optional["Pledge"] = Relationship(back_populates="evaluations")

    __table_args__ = (
        Index("idx_pledge_evals_created_at", "created_at"),
    )


# Expose metadata to integrate with tooling (e.g., Atlas SQLAlchemy provider)
metadata = SQLModel.metadata
