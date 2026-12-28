"""Pydantic schemas for StudySession CRUD and summaries."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StudySessionCreate(BaseModel):
    """Payload to log a new study session."""

    subject: str = Field(min_length=1, max_length=120)
    notes: str | None = Field(default=None, max_length=4000)
    started_at: datetime
    ended_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, gt=0, le=1440)

    @model_validator(mode="after")
    def validate_time_or_duration(self) -> "StudySessionCreate":
        if self.ended_at is not None:
            if self.ended_at <= self.started_at:
                raise ValueError("ended_at must be strictly after started_at.")
            computed_minutes = int((self.ended_at - self.started_at).total_seconds() // 60)
            if computed_minutes <= 0:
                raise ValueError("Study session duration must be at least 1 minute.")
            if (
                self.duration_minutes is not None
                and abs(self.duration_minutes - computed_minutes) > 1
            ):
                raise ValueError(
                    "duration_minutes must match the difference between started_at and ended_at."
                )
            self.duration_minutes = self.duration_minutes or computed_minutes
        elif self.duration_minutes is None:
            raise ValueError("Either ended_at or duration_minutes must be provided.")
        return self


class StudySessionUpdate(BaseModel):
    """Partial payload to update a study session."""

    subject: str | None = Field(default=None, min_length=1, max_length=120)
    notes: str | None = Field(default=None, max_length=4000)
    started_at: datetime | None = None
    ended_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, gt=0, le=1440)


class StudySessionResponse(BaseModel):
    """Study session resource representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
    subject: str
    notes: str | None
    started_at: datetime
    ended_at: datetime | None
    duration_minutes: int
    created_at: datetime
    updated_at: datetime


class StudyDailySummaryItem(BaseModel):
    """Daily aggregated study duration in user's local timezone."""

    date: date
    total_minutes: int
    session_count: int


class StudyWeeklySummaryItem(BaseModel):
    """Weekly aggregated study duration (ISO week starting Monday)."""

    week_start: date
    total_minutes: int
    session_count: int


class StudySummaryResponse(BaseModel):
    """Aggregated study session summary."""

    total_minutes: int
    total_hours: float
    total_sessions: int
    daily: list[StudyDailySummaryItem]
    weekly: list[StudyWeeklySummaryItem]
