"""Pydantic schemas for Habit tracking, completions, and streak metrics."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.habit import HabitFrequency


class HabitCreate(BaseModel):
    """Payload to create a new habit."""

    title: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    frequency_type: HabitFrequency = HabitFrequency.DAILY
    target_days: list[int] | None = Field(
        default=None,
        description="ISO weekday integers (0=Monday .. 6=Sunday) for custom_days frequency.",
    )
    target_per_week: int = Field(default=7, ge=1, le=7)

    @model_validator(mode="after")
    def validate_frequency(self) -> "HabitCreate":
        if self.frequency_type == HabitFrequency.DAILY:
            self.target_days = None
            self.target_per_week = 7
        elif self.frequency_type == HabitFrequency.CUSTOM_DAYS:
            if not self.target_days:
                raise ValueError("target_days must be provided when frequency_type is custom_days.")
            unique_days = sorted(set(self.target_days))
            if any(d < 0 or d > 6 for d in unique_days):
                raise ValueError("target_days values must be between 0 (Monday) and 6 (Sunday).")
            self.target_days = unique_days
            self.target_per_week = len(unique_days)
        else:
            # weekly
            self.target_days = None
        return self


class HabitUpdate(BaseModel):
    """Partial payload to update an existing habit."""

    title: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    frequency_type: HabitFrequency | None = None
    target_days: list[int] | None = None
    target_per_week: int | None = Field(default=None, ge=1, le=7)
    is_archived: bool | None = None


class HabitCompletionRequest(BaseModel):
    """Payload to record a habit completion for a local calendar date."""

    completed_date: date | None = Field(
        default=None,
        description="Local date in user's timezone. Defaults to today in user's timezone.",
    )


class HabitCompletionResponse(BaseModel):
    """Habit completion record representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    habit_id: uuid.UUID
    completed_date: date
    created_at: datetime


class HabitMetrics(BaseModel):
    """Computed streak and consistency metrics for a habit."""

    current_streak: int = Field(ge=0)
    longest_streak: int = Field(ge=0)
    consistency_percentage: float = Field(ge=0.0, le=100.0)
    total_completions: int = Field(ge=0)
    completed_today: bool


class HabitResponse(BaseModel):
    """Habit resource with computed metrics."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    description: str | None
    frequency_type: HabitFrequency
    target_days: list[int] | None
    target_per_week: int
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    metrics: HabitMetrics
