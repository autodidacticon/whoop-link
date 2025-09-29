from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import Column, Enum as SAEnum, Numeric, Index, JSON
from sqlmodel import SQLModel, Field


# -----------------------------
# Enumerations
# -----------------------------

class EvaluationCriterion(str, Enum):
    running_distance = "running_distance"
    running_time = "running_time"
    cycling_distance = "cycling_distance"
    cycling_time = "cycling_time"
    strength_sessions = "strength_sessions"
    recovery_score = "recovery_score"
    sleep_hours = "sleep_hours"


class PledgeStatus(str, Enum):
    active = "active"
    completed = "completed"
    failed = "failed"
    expired = "expired"
    cancelled = "cancelled"


# -----------------------------
# Models
# -----------------------------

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

    # Relationships - temporarily disabled for seeding
    # pledges: Mapped[List["Pledge"]] = Relationship(back_populates="user")

    __table_args__ = (
        # Unique constraints via indexes (email, username). For whoop_user_id, make it unique when not null at DB layer in migrations.
        Index("uq_users_email", "email", unique=True),
        Index("uq_users_username", "username", unique=True),
    )


class Pledge(SQLModel, table=True):
    __tablename__ = "pledges"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", nullable=False, index=True)

    amount: Decimal = Field(sa_column=Column(Numeric(10, 2), nullable=False))
    task: str = Field(nullable=False, max_length=1024, description="User provided pledge task description")

    deadline: datetime = Field(nullable=False, description="Deadline (UTC)")
    status: PledgeStatus = Field(
        sa_column=Column(
            SAEnum(PledgeStatus, name="pledge_status", native_enum=True),
            nullable=False,
            default=PledgeStatus.active,
        )
    )
    evaluation_criterion: EvaluationCriterion = Field(
        sa_column=Column(
            SAEnum(EvaluationCriterion, name="evaluation_criterion", native_enum=True),
            nullable=False,
        )
    )

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships - temporarily disabled for seeding
    # user: Mapped[Optional["User"]] = Relationship(back_populates="pledges")
    # evaluations: Mapped[List["PledgeEvaluation"]] = Relationship(back_populates="pledge")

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
    notes: Optional[str] = Field(default=None, description="Optional evaluation notes")
    data_snapshot: Optional[dict] = Field(default=None, sa_column=Column(JSON), description="Optional JSON snapshot of evidence/data")

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships - temporarily disabled for seeding
    # pledge: Mapped[Optional["Pledge"]] = Relationship(back_populates="evaluations")

    __table_args__ = (
        Index("idx_pledge_evals_created_at", "created_at"),
    )


# Expose metadata to integrate with tooling (e.g., Atlas SQLAlchemy provider)
metadata = SQLModel.metadata
