"""Pydantic schemas for real-data productivity analytics."""

from datetime import date

from pydantic import BaseModel, Field


class PeriodAnalyticsSummary(BaseModel):
    """Productivity summary for a specific date window (daily, weekly, monthly)."""

    period: str
    start_date: date
    end_date: date
    timezone: str
    study_minutes: int = Field(ge=0)
    study_hours: float = Field(ge=0.0)
    study_sessions_count: int = Field(ge=0)
    tasks_created: int = Field(ge=0)
    tasks_completed: int = Field(ge=0)
    task_completion_rate: float = Field(ge=0.0, le=100.0)
    habit_completions: int = Field(ge=0)
    habit_consistency_rate: float = Field(ge=0.0, le=100.0)
    active_goals: int = Field(ge=0)
    completed_goals: int = Field(ge=0)
    average_goal_progress: float = Field(ge=0.0, le=100.0)


class ProductivityTrendPoint(BaseModel):
    """Single day bucket in a productivity time-series."""

    date: date
    study_minutes: int = Field(ge=0)
    tasks_completed: int = Field(ge=0)
    habit_completions: int = Field(ge=0)


class ProductivityTrendsResponse(BaseModel):
    """Time-series productivity trends over a date window."""

    start_date: date
    end_date: date
    timezone: str
    points: list[ProductivityTrendPoint]
