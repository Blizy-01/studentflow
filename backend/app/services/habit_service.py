"""Habit tracking business logic, timezone-aware completions, and streak calculations."""

import uuid
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.exceptions import ConflictError, DomainValidationError, NotFoundError
from app.models.habit import Habit, HabitCompletion, HabitFrequency
from app.repositories.habit_repo import HabitRepository
from app.schemas.habit import HabitCreate, HabitMetrics, HabitResponse, HabitUpdate


def compute_habit_metrics(
    *,
    frequency_type: str,
    target_days: list[int] | None,
    target_per_week: int,
    completion_dates: set[date],
    created_date: date,
    today: date,
) -> HabitMetrics:
    """Compute current streak, longest streak, and consistency % for a habit.

    All dates (`completion_dates`, `created_date`, `today`) must already be in
    the user's local calendar timezone.
    """
    completed_today = today in completion_dates
    total_completions = len(completion_dates)

    if frequency_type == HabitFrequency.WEEKLY.value:
        current_streak, longest_streak, consistency = _compute_weekly_metrics(
            completion_dates=completion_dates,
            target_per_week=target_per_week,
            created_date=created_date,
            today=today,
        )
    else:
        scheduled_weekdays = (
            set(target_days)
            if frequency_type == HabitFrequency.CUSTOM_DAYS.value and target_days
            else {0, 1, 2, 3, 4, 5, 6}
        )
        current_streak, longest_streak, consistency = _compute_scheduled_day_metrics(
            completion_dates=completion_dates,
            scheduled_weekdays=scheduled_weekdays,
            created_date=created_date,
            today=today,
        )

    return HabitMetrics(
        current_streak=current_streak,
        longest_streak=longest_streak,
        consistency_percentage=round(consistency, 1),
        total_completions=total_completions,
        completed_today=completed_today,
    )


def _compute_scheduled_day_metrics(
    *,
    completion_dates: set[date],
    scheduled_weekdays: set[int],
    created_date: date,
    today: date,
) -> tuple[int, int, float]:
    # 1. Current streak: walk backwards from `today`.
    # If `today` is a scheduled day and not yet completed, allow the streak to
    # remain active from the most recent prior scheduled day.
    current_streak = 0
    cursor = today
    if cursor.weekday() in scheduled_weekdays and cursor not in completion_dates:
        cursor -= timedelta(days=1)

    earliest_possible = min(completion_dates) if completion_dates else created_date
    while cursor >= earliest_possible:
        if cursor.weekday() in scheduled_weekdays:
            if cursor in completion_dates:
                current_streak += 1
            else:
                break
        cursor -= timedelta(days=1)

    # 2. Longest streak across all completion dates
    longest_streak = 0
    if completion_dates:
        run = 0
        scan = min(completion_dates)
        end_scan = max(max(completion_dates), today)
        while scan <= end_scan:
            if scan.weekday() in scheduled_weekdays:
                if scan in completion_dates:
                    run += 1
                    longest_streak = max(longest_streak, run)
                else:
                    run = 0
            elif scan in completion_dates:
                # Extra completion on a non-scheduled day doesn't break the streak
                pass
            scan += timedelta(days=1)

    # 3. Consistency % since creation date up to today
    start_window = min(created_date, today)
    scheduled_total = 0
    scheduled_completed = 0
    day = start_window
    while day <= today:
        if day.weekday() in scheduled_weekdays:
            scheduled_total += 1
            if day in completion_dates:
                scheduled_completed += 1
        day += timedelta(days=1)

    consistency = (scheduled_completed / scheduled_total * 100.0) if scheduled_total > 0 else 0.0
    return current_streak, longest_streak, min(consistency, 100.0)


def _compute_weekly_metrics(
    *,
    completion_dates: set[date],
    target_per_week: int,
    created_date: date,
    today: date,
) -> tuple[int, int, float]:
    week_counts: dict[date, int] = defaultdict(int)
    for d in completion_dates:
        wk = d - timedelta(days=d.weekday())
        week_counts[wk] += 1

    current_week = today - timedelta(days=today.weekday())
    current_streak = 0
    wk_cursor = current_week
    if week_counts.get(wk_cursor, 0) < target_per_week:
        wk_cursor -= timedelta(days=7)

    earliest_week = (
        min(completion_dates) - timedelta(days=min(completion_dates).weekday())
        if completion_dates
        else current_week
    )
    while wk_cursor >= earliest_week:
        if week_counts.get(wk_cursor, 0) >= target_per_week:
            current_streak += 1
            wk_cursor -= timedelta(days=7)
        else:
            break

    longest_streak = 0
    if completion_dates:
        run = 0
        wk_scan = earliest_week
        while wk_scan <= current_week:
            if week_counts.get(wk_scan, 0) >= target_per_week:
                run += 1
                longest_streak = max(longest_streak, run)
            else:
                run = 0
            wk_scan += timedelta(days=7)

    elapsed_days = max((today - min(created_date, today)).days + 1, 1)
    expected = max((elapsed_days / 7.0) * target_per_week, 1.0)
    consistency = min((len(completion_dates) / expected) * 100.0, 100.0)
    return current_streak, longest_streak, consistency


class HabitService:
    """Handles habit management, completion logging, and streak reporting."""

    def __init__(self, habit_repo: HabitRepository) -> None:
        self.habit_repo = habit_repo

    @staticmethod
    def _today_in_tz(timezone_name: str) -> date:
        return datetime.now(UTC).astimezone(ZoneInfo(timezone_name)).date()

    @staticmethod
    def _created_date_in_tz(created_at: datetime, timezone_name: str) -> date:
        aware = created_at.replace(tzinfo=UTC) if created_at.tzinfo is None else created_at
        return aware.astimezone(ZoneInfo(timezone_name)).date()

    def _to_response(self, habit: Habit, timezone_name: str) -> HabitResponse:
        today = self._today_in_tz(timezone_name)
        created_date = self._created_date_in_tz(habit.created_at, timezone_name)
        completion_dates = {c.completed_date for c in habit.completions}
        metrics = compute_habit_metrics(
            frequency_type=habit.frequency_type,
            target_days=habit.target_days,
            target_per_week=habit.target_per_week,
            completion_dates=completion_dates,
            created_date=created_date,
            today=today,
        )
        return HabitResponse(
            id=habit.id,
            owner_id=habit.owner_id,
            title=habit.title,
            description=habit.description,
            frequency_type=HabitFrequency(habit.frequency_type),
            target_days=habit.target_days,
            target_per_week=habit.target_per_week,
            is_archived=habit.is_archived,
            created_at=habit.created_at,
            updated_at=habit.updated_at,
            metrics=metrics,
        )

    async def create_habit(
        self, owner_id: uuid.UUID, payload: HabitCreate, timezone_name: str
    ) -> HabitResponse:
        habit = await self.habit_repo.create(
            owner_id=owner_id,
            title=payload.title.strip(),
            description=payload.description,
            frequency_type=payload.frequency_type,
            target_days=payload.target_days,
            target_per_week=payload.target_per_week,
        )
        return self._to_response(habit, timezone_name)

    async def get_habit(
        self, habit_id: uuid.UUID, owner_id: uuid.UUID, timezone_name: str
    ) -> HabitResponse:
        habit = await self.habit_repo.get_by_id(habit_id, owner_id)
        if habit is None:
            raise NotFoundError("Habit not found.")
        return self._to_response(habit, timezone_name)

    async def list_habits(
        self, *, owner_id: uuid.UUID, timezone_name: str, include_archived: bool = False
    ) -> list[HabitResponse]:
        habits = await self.habit_repo.list_habits(
            owner_id=owner_id, include_archived=include_archived
        )
        return [self._to_response(h, timezone_name) for h in habits]

    async def update_habit(
        self,
        habit_id: uuid.UUID,
        owner_id: uuid.UUID,
        payload: HabitUpdate,
        timezone_name: str,
    ) -> HabitResponse:
        habit = await self.habit_repo.get_by_id(habit_id, owner_id)
        if habit is None:
            raise NotFoundError("Habit not found.")

        updates = payload.model_dump(exclude_unset=True)
        if "title" in updates and updates["title"] is not None:
            habit.title = updates["title"].strip()
        if "description" in updates:
            habit.description = updates["description"]
        if "is_archived" in updates and updates["is_archived"] is not None:
            habit.is_archived = updates["is_archived"]

        new_freq = updates.get("frequency_type")
        if new_freq is not None:
            habit.frequency_type = new_freq.value

        if habit.frequency_type == HabitFrequency.DAILY.value:
            habit.target_days = None
            habit.target_per_week = 7
        elif habit.frequency_type == HabitFrequency.CUSTOM_DAYS.value:
            days = updates.get("target_days", habit.target_days)
            if not days:
                raise DomainValidationError(
                    "target_days must be provided when frequency_type is custom_days."
                )
            unique_days = sorted(set(days))
            if any(d < 0 or d > 6 for d in unique_days):
                raise DomainValidationError("target_days must contain integers from 0 to 6.")
            habit.target_days = unique_days
            habit.target_per_week = len(unique_days)
        else:
            habit.target_days = None
            if "target_per_week" in updates and updates["target_per_week"] is not None:
                habit.target_per_week = updates["target_per_week"]

        saved = await self.habit_repo.save(habit)
        return self._to_response(saved, timezone_name)

    async def delete_habit(self, habit_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        habit = await self.habit_repo.get_by_id(habit_id, owner_id)
        if habit is None:
            raise NotFoundError("Habit not found.")
        await self.habit_repo.delete(habit)

    async def record_completion(
        self,
        *,
        habit_id: uuid.UUID,
        owner_id: uuid.UUID,
        timezone_name: str,
        completed_date: date | None = None,
    ) -> HabitCompletion:
        habit = await self.habit_repo.get_by_id(habit_id, owner_id)
        if habit is None:
            raise NotFoundError("Habit not found.")

        target_date = completed_date or self._today_in_tz(timezone_name)
        if target_date > self._today_in_tz(timezone_name):
            raise DomainValidationError("Cannot record a habit completion in the future.")

        existing = await self.habit_repo.get_completion(habit_id, owner_id, target_date)
        if existing is not None:
            raise ConflictError("Habit already marked completed for this date.")

        return await self.habit_repo.add_completion(
            habit_id=habit_id, owner_id=owner_id, completed_date=target_date
        )

    async def remove_completion(
        self, *, habit_id: uuid.UUID, owner_id: uuid.UUID, completed_date: date
    ) -> None:
        habit = await self.habit_repo.get_by_id(habit_id, owner_id)
        if habit is None:
            raise NotFoundError("Habit not found.")
        record = await self.habit_repo.get_completion(habit_id, owner_id, completed_date)
        if record is None:
            raise NotFoundError("Habit completion record not found for that date.")
        await self.habit_repo.delete_completion(record)

    async def list_completions(
        self,
        *,
        habit_id: uuid.UUID,
        owner_id: uuid.UUID,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[HabitCompletion]:
        habit = await self.habit_repo.get_by_id(habit_id, owner_id)
        if habit is None:
            raise NotFoundError("Habit not found.")
        return await self.habit_repo.list_completions(
            habit_id=habit_id,
            owner_id=owner_id,
            start_date=start_date,
            end_date=end_date,
        )
