"""Integration tests for Task and StudySession APIs, filtering, and isolation."""

import pytest
from httpx import AsyncClient

from tests.conftest import register_and_login


@pytest.mark.asyncio
async def test_task_crud_lifecycle_filtering_and_isolation(client: AsyncClient) -> None:
    tok_a = (await register_and_login(client, email="ta@example.com"))["Authorization"]
    tok_b = (await register_and_login(client, email="tb@example.com"))["Authorization"]
    user_a = {"Authorization": tok_a}
    user_b = {"Authorization": tok_b}

    # Create tasks for User A
    t1 = await client.post(
        "/api/v1/tasks",
        json={
            "title": "Finish Linear Algebra Homework",
            "priority": "high",
            "category": "Math",
        },
        headers=user_a,
    )
    assert t1.status_code == 201
    t1_id = t1.json()["id"]
    assert t1.json()["completed_at"] is None

    t2 = await client.post(
        "/api/v1/tasks",
        json={
            "title": "Read Biology Chapter 4",
            "priority": "low",
            "category": "Biology",
        },
        headers=user_a,
    )
    assert t2.status_code == 201

    # Complete t1 -> sets completed_at
    comp = await client.patch(
        f"/api/v1/tasks/{t1_id}",
        json={"status": "completed"},
        headers=user_a,
    )
    assert comp.status_code == 200
    assert comp.json()["completed_at"] is not None

    # Reopen t1 -> clears completed_at
    reopen = await client.patch(
        f"/api/v1/tasks/{t1_id}",
        json={"status": "in_progress"},
        headers=user_a,
    )
    assert reopen.status_code == 200
    assert reopen.json()["completed_at"] is None

    # Filter & search
    search_resp = await client.get(
        "/api/v1/tasks?search=Algebra&priority=high",
        headers=user_a,
    )
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1
    assert search_resp.json()["items"][0]["id"] == t1_id

    # Cross-user isolation: User B cannot view, update, or delete User A's task
    assert (await client.get(f"/api/v1/tasks/{t1_id}", headers=user_b)).status_code == 404
    assert (
        await client.patch(f"/api/v1/tasks/{t1_id}", json={"title": "Hacked"}, headers=user_b)
    ).status_code == 404
    assert (await client.delete(f"/api/v1/tasks/{t1_id}", headers=user_b)).status_code == 404

    # User A deletes task
    assert (await client.delete(f"/api/v1/tasks/{t1_id}", headers=user_a)).status_code == 204
    assert (await client.get(f"/api/v1/tasks/{t1_id}", headers=user_a)).status_code == 404


@pytest.mark.asyncio
async def test_study_sessions_validation_and_summary(client: AsyncClient) -> None:
    headers = {
        "Authorization": (
            await register_and_login(
                client, email="study@example.com", timezone="America/New_York"
            )
        )["Authorization"]
    }

    # Negative / zero duration rejected
    neg = await client.post(
        "/api/v1/study-sessions",
        json={
            "subject": "Physics",
            "started_at": "2026-05-10T10:00:00Z",
            "duration_minutes": -15,
        },
        headers=headers,
    )
    assert neg.status_code == 422

    # ended_at before started_at rejected
    bad_range = await client.post(
        "/api/v1/study-sessions",
        json={
            "subject": "Physics",
            "started_at": "2026-05-10T12:00:00Z",
            "ended_at": "2026-05-10T11:00:00Z",
        },
        headers=headers,
    )
    assert bad_range.status_code == 422

    # Valid session with start & end time
    s1 = await client.post(
        "/api/v1/study-sessions",
        json={
            "subject": "Algorithms",
            "notes": "Dynamic programming",
            "started_at": "2026-05-10T14:00:00Z",
            "ended_at": "2026-05-10T15:30:00Z",
        },
        headers=headers,
    )
    assert s1.status_code == 201
    assert s1.json()["duration_minutes"] == 90

    # Valid session with explicit duration
    s2 = await client.post(
        "/api/v1/study-sessions",
        json={
            "subject": "Algorithms",
            "started_at": "2026-05-11T14:00:00Z",
            "duration_minutes": 45,
        },
        headers=headers,
    )
    assert s2.status_code == 201

    summary = await client.get("/api/v1/study-sessions/summary?subject=Algorithms", headers=headers)
    assert summary.status_code == 200
    data = summary.json()
    assert data["total_minutes"] == 135
    assert data["total_hours"] == 2.25
    assert data["total_sessions"] == 2
    assert len(data["daily"]) == 2
