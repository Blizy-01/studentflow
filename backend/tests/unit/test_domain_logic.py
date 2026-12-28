"""Unit tests for pure domain logic: habit streaks, goal progress, and security."""

from datetime import date
from types import SimpleNamespace

from app.core.security import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.habit import HabitFrequency
from app.services.goal_service import calculate_goal_progress
from app.services.habit_service import compute_habit_metrics


def test_password_hashing_and_verification() -> None:
    hashed = hash_password("SecurePass99")
    assert hashed != "SecurePass99"
    assert verify_password("SecurePass99", hashed) is True
    assert verify_password("WrongPass99", hashed) is False


def test_jwt_access_token_roundtrip() -> None:
    token = create_access_token("user-123")
    payload = decode_token(token, expected_type="access")
    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"


def test_daily_habit_streak_active_when_yesterday_completed() -> None:
    today = date(2026, 5, 10)
    completions = {date(2026, 5, 7), date(2026, 5, 8), date(2026, 5, 9)}
    metrics = compute_habit_metrics(
        frequency_type=HabitFrequency.DAILY.value,
        target_days=None,
        target_per_week=7,
        completion_dates=completions,
        created_date=date(2026, 5, 7),
        today=today,
    )
    assert metrics.current_streak == 3
    assert metrics.longest_streak == 3
    assert metrics.completed_today is False
    assert metrics.consistency_percentage == 75.0


def test_daily_habit_streak_broken_after_missed_day() -> None:
    today = date(2026, 5, 10)
    completions = {date(2026, 5, 5), date(2026, 5, 6), date(2026, 5, 7), date(2026, 5, 10)}
    metrics = compute_habit_metrics(
        frequency_type=HabitFrequency.DAILY.value,
        target_days=None,
        target_per_week=7,
        completion_dates=completions,
        created_date=date(2026, 5, 5),
        today=today,
    )
    assert metrics.current_streak == 1
    assert metrics.longest_streak == 3
    assert metrics.completed_today is True


def test_custom_days_habit_skips_unscheduled_days() -> None:
    # Mon=0, Wed=2, Fri=4. 2026-05-04 is Monday.
    today = date(2026, 5, 8)  # Friday
    completions = {date(2026, 5, 4), date(2026, 5, 6), date(2026, 5, 8)}  # Mon, Wed, Fri
    metrics = compute_habit_metrics(
        frequency_type=HabitFrequency.CUSTOM_DAYS.value,
        target_days=[0, 2, 4],
        target_per_week=3,
        completion_dates=completions,
        created_date=date(2026, 5, 4),
        today=today,
    )
    assert metrics.current_streak == 3
    assert metrics.longest_streak == 3
    assert metrics.consistency_percentage == 100.0


def test_weekly_habit_streak_across_iso_weeks() -> None:
    today = date(2026, 5, 13)  # Wednesday of week 2026-05-11
    # Week 1 (2026-04-27): 2 completions
    # Week 2 (2026-05-04): 2 completions
    # Week 3 (2026-05-11): 1 completion so far (still in progress)
    completions = {
        date(2026, 4, 27),
        date(2026, 4, 29),
        date(2026, 5, 4),
        date(2026, 5, 6),
        date(2026, 5, 11),
    }
    metrics = compute_habit_metrics(
        frequency_type=HabitFrequency.WEEKLY.value,
        target_days=None,
        target_per_week=2,
        completion_dates=completions,
        created_date=date(2026, 4, 27),
        today=today,
    )
    assert metrics.current_streak == 2
    assert metrics.longest_streak == 2


def test_goal_progress_calculation() -> None:
    assert calculate_goal_progress([]) == (0, 0, 0.0)
    milestones = [
        SimpleNamespace(is_completed=True),
        SimpleNamespace(is_completed=False),
        SimpleNamespace(is_completed=True),
    ]
    assert calculate_goal_progress(milestones) == (3, 2, 66.7)  # type: ignore[arg-type]
