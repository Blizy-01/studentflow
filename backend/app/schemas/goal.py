"""Pydantic schemas for Goals and GoalMilestones."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.goal import GoalStatus


class MilestoneCreate(BaseModel):
    """Payload to add a milestone to a goal."""

    title: str = Field(min_length=1, max_length=200)
    position: int = Field(default=0, ge=0)


class MilestoneUpdate(BaseModel):
    """Partial payload to update a milestone."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    is_completed: bool | None = None
    position: int | None = Field(default=None, ge=0)


class MilestoneResponse(BaseModel):
    """Goal milestone representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    goal_id: uuid.UUID
    title: str
    is_completed: bool
    completed_at: datetime | None
    position: int
    created_at: datetime
    updated_at: datetime


class GoalCreate(BaseModel):
    """Payload to create a new goal."""

    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    target_date: date | None = None
    status: GoalStatus = GoalStatus.NOT_STARTED


class GoalUpdate(BaseModel):
    """Partial payload to update an existing goal."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    target_date: date | None = None
    status: GoalStatus | None = None


class GoalResponse(BaseModel):
    """Goal resource with milestones and calculated progress."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    description: str | None
    target_date: date | None
    status: GoalStatus
    created_at: datetime
    updated_at: datetime
    milestones: list[MilestoneResponse] = []
    total_milestones: int = Field(ge=0)
    completed_milestones: int = Field(ge=0)
    progress_percentage: float = Field(ge=0.0, le=100.0)
