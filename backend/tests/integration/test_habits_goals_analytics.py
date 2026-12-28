"""Integration tests for Habits, Goals & Milestones, Analytics, and Health endpoints."""

from datetime import UTC, datetime

import pytest
from httpx import AsyncClient

from tests.conftest import register_and_login


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


@pytest.mark.asyncio
async def test_habits_completions_and_streaks(client: AsyncClient) -> None:
    headers = {
        "Authorization": (await register_and_login(client, email="hab@example.com"))[
            "Authorization"
        ]
    }

    habit = await client.post(
        "/api/v1/habits",
        json={
            "title": "Review Anki Flashcards",
            "frequency_type": "daily",
        },
        headers=headers,
    )
    assert habit.status_code == 201
    habit_id = habit.json()["id"]

    # Record completion for today
    c1 = await client.post(f"/api/v1/habits/{habit_id}/completions", headers=headers)
    assert c1.status_code == 201
    comp_date = c1.json()["completed_date"]

    # Duplicate completion on same date -> 409
    dup = await client.post(
        f"/api/v1/habits/{habit_id}/completions",
        json={"completed_date": comp_date},
        headers=headers,
    )
    assert dup.status_code == 409

    # Future date completion -> 422
    fut = await client.post(
        f"/api/v1/habits/{habit_id}/completions",
        json={"completed_date": "2099-01-01"},
        headers=headers,
    )
    assert fut.status_code == 422

    # Check streak metrics
    fetched = await client.get(f"/api/v1/habits/{habit_id}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["metrics"]["current_streak"] == 1
    assert fetched.json()["metrics"]["completed_today"] is True

    # Remove completion
    rem = await client.delete(
        f"/api/v1/habits/{habit_id}/completions/{comp_date}", headers=headers
    )
    assert rem.status_code == 204


@pytest.mark.asyncio
async def test_goals_milestones_progress_and_analytics(client: AsyncClient) -> None:
    user_a = {
        "Authorization": (await register_and_login(client, email="goal_a@example.com"))[
            "Authorization"
        ]
    }
    user_b = {
        "Authorization": (await register_and_login(client, email="goal_b@example.com"))[
            "Authorization"
        ]
    }

    # Create goal with 0 milestones -> 0% progress
    g_resp = await client.post(
        "/api/v1/goals",
        json={"title": "Master Systems Programming", "status": "in_progress"},
        headers=user_a,
    )
    assert g_resp.status_code == 201
    goal_id = g_resp.json()["id"]
    assert g_resp.json()["progress_percentage"] == 0.0

    # Add 2 milestones
    m1 = (
        await client.post(
            f"/api/v1/goals/{goal_id}/milestones",
            json={"title": "Build memory allocator", "position": 1},
            headers=user_a,
        )
    ).json()
    await client.post(
        f"/api/v1/goals/{goal_id}/milestones",
        json={"title": "Implement shell", "position": 2},
        headers=user_a,
    )

    # Complete 1 of 2 -> 50.0%
    tog = await client.patch(
        f"/api/v1/goals/{goal_id}/milestones/{m1['id']}",
        json={"is_completed": True},
        headers=user_a,
    )
    assert tog.status_code == 200
    assert tog.json()["is_completed"] is True

    goal_after = (await client.get(f"/api/v1/goals/{goal_id}", headers=user_a)).json()
    assert goal_after["completed_milestones"] == 1
    assert goal_after["total_milestones"] == 2
    assert goal_after["progress_percentage"] == 50.0

    # Cross-user isolation on goals & milestones
    assert (await client.get(f"/api/v1/goals/{goal_id}", headers=user_b)).status_code == 404

    # Log a study session and completed task today, verify analytics reflects real records
    now_iso = datetime.now(UTC).isoformat()
    await client.post(
        "/api/v1/study-sessions",
        json={"subject": "Systems", "started_at": now_iso, "duration_minutes": 60},
        headers=user_a,
    )
    await client.post(
        "/api/v1/tasks",
        json={"title": "Read OSTEP Ch 5", "status": "completed"},
        headers=user_a,
    )

    daily = await client.get("/api/v1/analytics/daily", headers=user_a)
    assert daily.status_code == 200
    d_body = daily.json()
    assert d_body["study_minutes"] == 60
    assert d_body["study_hours"] == 1.0
    assert d_body["tasks_completed"] == 1
    assert d_body["average_goal_progress"] == 50.0

    # User B's analytics remain completely isolated (zeroed)
    daily_b = (await client.get("/api/v1/analytics/daily", headers=user_b)).json()
    assert daily_b["study_minutes"] == 0
    assert daily_b["tasks_completed"] == 0

    trends = await client.get("/api/v1/analytics/trends?days=7", headers=user_a)
    assert trends.status_code == 200
    assert len(trends.json()["points"]) == 7
