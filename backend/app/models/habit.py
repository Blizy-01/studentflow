"""Habit and HabitCompletion ORM models."""

import uuid
from datetime import date, datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utc_now

if TYPE_CHECKING:
    from app.models.user import User


class HabitFrequency(StrEnum):
    """Supported habit scheduling frequencies."""

    DAILY = "daily"
    WEEKLY = "weekly"
    CUSTOM_DAYS = "custom_days"


class Habit(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Recurring habit tracked by a user."""

    __tablename__ = "habits"
    __table_args__ = (
        CheckConstraint("target_per_week >= 1 AND target_per_week <= 7", name="ck_habit_target"),
        Index("ix_habits_owner_archived", "owner_id", "is_archived"),
    )

    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    frequency_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default=HabitFrequency.DAILY.value
    )
    # List of ISO weekday integers: 0=Monday .. 6=Sunday (used for custom_days)
    target_days: Mapped[list[int] | None] = mapped_column(JSON, nullable=True)
    target_per_week: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    owner: Mapped["User"] = relationship(back_populates="habits")
    completions: Mapped[list["HabitCompletion"]] = relationship(
        back_populates="habit", cascade="all, delete-orphan"
    )


class HabitCompletion(UUIDPrimaryKeyMixin, Base):
    """Daily completion record for a habit in the user's local calendar date."""

    __tablename__ = "habit_completions"
    __table_args__ = (
        UniqueConstraint("habit_id", "completed_date", name="uq_habit_completion_day"),
        Index("ix_habit_completions_owner_date", "owner_id", "completed_date"),
    )

    habit_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("habits.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    completed_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    habit: Mapped["Habit"] = relationship(back_populates="completions")
