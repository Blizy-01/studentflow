"""Real-data productivity analytics service."""

import uuid
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.models.goal import GoalStatus
from app.models.task import TaskStatus
from app.repositories.goal_repo import GoalRepository
from app.repositories.habit_repo import HabitRepository
from app.repositories.study_repo import StudySessionRepository
from app.repositories.task_repo import TaskRepository
from app.schemas.analytics import (
    PeriodAnalyticsSummary,
    ProductivityTrendPoint,
    ProductivityTrendsResponse,
)
from app.services.goal_service import calculate_goal_progress
from app.services.habit_service import compute_habit_metrics


def _local_date(dt: datetime, tz_name: str) -> date:
    aware = dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt
    return aware.astimezone(ZoneInfo(tz_name)).date()


class AnalyticsService:
    """Aggregates real persisted user records into productivity summaries and trends."""

    def __init__(
        self,
        *,
        task_repo: TaskRepository,
        study_repo: StudySessionRepository,
        habit_repo: HabitRepository,
        goal_repo: GoalRepository,
    ) -> None:
        self.task_repo = task_repo
        self.study_repo = study_repo
        self.habit_repo = habit_repo
        self.goal_repo = goal_repo

    async def get_period_summary(
        self,
        *,
        owner_id: uuid.UUID,
        timezone_name: str,
        period: str,
    ) -> PeriodAnalyticsSummary:
        today = datetime.now(UTC).astimezone(ZoneInfo(timezone_name)).date()
        if period == "daily":
            start_date = today
        elif period == "weekly":
            start_date = today - timedelta(days=6)
        elif period == "monthly":
            start_date = today - timedelta(days=29)
        else:
            start_date = today

        end_date = today

        # 1. Study sessions
        sessions = await self.study_repo.list_in_range(owner_id=owner_id)
        period_sessions = [
            s
            for s in sessions
            if start_date <= _local_date(s.started_at, timezone_name) <= end_date
        ]
        study_minutes = sum(s.duration_minutes for s in period_sessions)

        # 2. Tasks
        tasks = await self.task_repo.list_all_for_owner(owner_id)
        tasks_created = sum(
            1 for t in tasks if start_date <= _local_date(t.created_at, timezone_name) <= end_date
        )
        tasks_completed = sum(
            1
            for t in tasks
            if t.status == TaskStatus.COMPLETED.value
            and t.completed_at is not None
            and start_date <= _local_date(t.completed_at, timezone_name) <= end_date
        )
        total_active_or_completed = sum(
            1 for t in tasks if t.status != TaskStatus.ARCHIVED.value
        )
        total_completed_all = sum(1 for t in tasks if t.status == TaskStatus.COMPLETED.value)
        task_completion_rate = (
            round((total_completed_all / total_active_or_completed) * 100.0, 1)
            if total_active_or_completed > 0
            else 0.0
        )

        # 3. Habits
        habits = await self.habit_repo.list_habits(owner_id=owner_id, include_archived=False)
        habit_completions_in_period = 0
        consistency_values: list[float] = []
        for h in habits:
            comp_dates = {c.completed_date for c in h.completions}
            habit_completions_in_period += sum(
                1 for d in comp_dates if start_date <= d <= end_date
            )
            metrics = compute_habit_metrics(
                frequency_type=h.frequency_type,
                target_days=h.target_days,
                target_per_week=h.target_per_week,
                completion_dates=comp_dates,
                created_date=_local_date(h.created_at, timezone_name),
                today=today,
            )
            consistency_values.append(metrics.consistency_percentage)

        habit_consistency_rate = (
            round(sum(consistency_values) / len(consistency_values), 1)
            if consistency_values
            else 0.0
        )

        # 4. Goals
        goals = await self.goal_repo.list_goals(owner_id=owner_id)
        active_goals = sum(
            1
            for g in goals
            if g.status in (GoalStatus.NOT_STARTED.value, GoalStatus.IN_PROGRESS.value)
        )
        completed_goals = sum(1 for g in goals if g.status == GoalStatus.COMPLETED.value)
        goal_progresses = [calculate_goal_progress(g.milestones)[2] for g in goals]
        average_goal_progress = (
            round(sum(goal_progresses) / len(goal_progresses), 1) if goal_progresses else 0.0
        )

        return PeriodAnalyticsSummary(
            period=period,
            start_date=start_date,
            end_date=end_date,
            timezone=timezone_name,
            study_minutes=study_minutes,
            study_hours=round(study_minutes / 60.0, 2),
            study_sessions_count=len(period_sessions),
            tasks_created=tasks_created,
            tasks_completed=tasks_completed,
            task_completion_rate=task_completion_rate,
            habit_completions=habit_completions_in_period,
            habit_consistency_rate=habit_consistency_rate,
            active_goals=active_goals,
            completed_goals=completed_goals,
            average_goal_progress=average_goal_progress,
        )

    async def get_trends(
        self,
        *,
        owner_id: uuid.UUID,
        timezone_name: str,
        days: int = 14,
    ) -> ProductivityTrendsResponse:
        today = datetime.now(UTC).astimezone(ZoneInfo(timezone_name)).date()
        start_date = today - timedelta(days=days - 1)

        study_by_day: dict[date, int] = defaultdict(int)
        tasks_by_day: dict[date, int] = defaultdict(int)
        habits_by_day: dict[date, int] = defaultdict(int)

        sessions = await self.study_repo.list_in_range(owner_id=owner_id)
        for s in sessions:
            d = _local_date(s.started_at, timezone_name)
            if start_date <= d <= today:
                study_by_day[d] += s.duration_minutes

        tasks = await self.task_repo.list_all_for_owner(owner_id)
        for t in tasks:
            if t.status == TaskStatus.COMPLETED.value and t.completed_at is not None:
                d = _local_date(t.completed_at, timezone_name)
                if start_date <= d <= today:
                    tasks_by_day[d] += 1

        habits = await self.habit_repo.list_habits(owner_id=owner_id, include_archived=True)
        for h in habits:
            for c in h.completions:
                if start_date <= c.completed_date <= today:
                    habits_by_day[c.completed_date] += 1

        points: list[ProductivityTrendPoint] = []
        cursor = start_date
        while cursor <= today:
            points.append(
                ProductivityTrendPoint(
                    date=cursor,
                    study_minutes=study_by_day[cursor],
                    tasks_completed=tasks_by_day[cursor],
                    habit_completions=habits_by_day[cursor],
                )
            )
            cursor += timedelta(days=1)

        return ProductivityTrendsResponse(
            start_date=start_date,
            end_date=today,
            timezone=timezone_name,
            points=points,
        )
