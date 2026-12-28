"""Study session business logic and timezone-aware summaries."""

import uuid
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.exceptions import DomainValidationError, NotFoundError
from app.models.study_session import StudySession
from app.repositories.study_repo import StudySessionRepository
from app.schemas.common import PaginatedResponse
from app.schemas.study_session import (
    StudyDailySummaryItem,
    StudySessionCreate,
    StudySessionResponse,
    StudySessionUpdate,
    StudySummaryResponse,
    StudyWeeklySummaryItem,
)


def _to_local_date(dt: datetime, tz_name: str) -> date:
    """Convert a UTC or naive-UTC datetime into a local calendar date in tz_name."""
    aware = dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt
    return aware.astimezone(ZoneInfo(tz_name)).date()


class StudySessionService:
    """Handles study session logging, validation, and duration summaries."""

    def __init__(self, study_repo: StudySessionRepository) -> None:
        self.study_repo = study_repo

    async def create_session(
        self, owner_id: uuid.UUID, payload: StudySessionCreate
    ) -> StudySession:
        assert payload.duration_minutes is not None
        return await self.study_repo.create(
            owner_id=owner_id,
            subject=payload.subject.strip(),
            notes=payload.notes,
            started_at=payload.started_at,
            ended_at=payload.ended_at,
            duration_minutes=payload.duration_minutes,
        )

    async def get_session(self, session_id: uuid.UUID, owner_id: uuid.UUID) -> StudySession:
        session = await self.study_repo.get_by_id(session_id, owner_id)
        if session is None:
            raise NotFoundError("Study session not found.")
        return session

    async def list_sessions(
        self,
        *,
        owner_id: uuid.UUID,
        page: int,
        page_size: int,
        subject: str | None = None,
        start_from: datetime | None = None,
        start_to: datetime | None = None,
    ) -> PaginatedResponse[StudySessionResponse]:
        rows, total = await self.study_repo.list_sessions(
            owner_id=owner_id,
            page=page,
            page_size=page_size,
            subject=subject,
            start_from=start_from,
            start_to=start_to,
        )
        items = [StudySessionResponse.model_validate(row) for row in rows]
        return PaginatedResponse.create(
            items=items, total=total, page=page, page_size=page_size
        )

    async def update_session(
        self, session_id: uuid.UUID, owner_id: uuid.UUID, payload: StudySessionUpdate
    ) -> StudySession:
        record = await self.get_session(session_id, owner_id)
        updates = payload.model_dump(exclude_unset=True)

        if "subject" in updates and updates["subject"] is not None:
            record.subject = updates["subject"].strip()
        if "notes" in updates:
            record.notes = updates["notes"]

        new_start = updates.get("started_at", record.started_at)
        new_end = updates.get("ended_at", record.ended_at)
        new_duration = updates.get("duration_minutes", record.duration_minutes)

        if new_end is not None:
            start_cmp = new_start.replace(tzinfo=UTC) if new_start.tzinfo is None else new_start
            end_cmp = new_end.replace(tzinfo=UTC) if new_end.tzinfo is None else new_end
            if end_cmp <= start_cmp:
                raise DomainValidationError("ended_at must be strictly after started_at.")
            computed = int((end_cmp - start_cmp).total_seconds() // 60)
            if computed <= 0:
                raise DomainValidationError("Study session duration must be at least 1 minute.")
            if "duration_minutes" in updates and updates["duration_minutes"] is not None:
                if abs(updates["duration_minutes"] - computed) > 1:
                    raise DomainValidationError(
                        "duration_minutes must match started_at and ended_at."
                    )
            else:
                new_duration = computed

        if new_duration <= 0:
            raise DomainValidationError("duration_minutes must be positive.")

        record.started_at = new_start
        record.ended_at = new_end
        record.duration_minutes = new_duration
        return await self.study_repo.save(record)

    async def delete_session(self, session_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        record = await self.get_session(session_id, owner_id)
        await self.study_repo.delete(record)

    async def get_summary(
        self,
        *,
        owner_id: uuid.UUID,
        timezone_name: str,
        subject: str | None = None,
        start_from: datetime | None = None,
        start_to: datetime | None = None,
    ) -> StudySummaryResponse:
        sessions = await self.study_repo.list_in_range(
            owner_id=owner_id,
            subject=subject,
            start_from=start_from,
            start_to=start_to,
        )

        daily_minutes: dict[date, int] = defaultdict(int)
        daily_counts: dict[date, int] = defaultdict(int)
        weekly_minutes: dict[date, int] = defaultdict(int)
        weekly_counts: dict[date, int] = defaultdict(int)

        total_minutes = 0
        for s in sessions:
            total_minutes += s.duration_minutes
            local_day = _to_local_date(s.started_at, timezone_name)
            week_start = local_day - timedelta(days=local_day.weekday())
            daily_minutes[local_day] += s.duration_minutes
            daily_counts[local_day] += 1
            weekly_minutes[week_start] += s.duration_minutes
            weekly_counts[week_start] += 1

        daily_items = [
            StudyDailySummaryItem(
                date=day,
                total_minutes=daily_minutes[day],
                session_count=daily_counts[day],
            )
            for day in sorted(daily_minutes.keys(), reverse=True)
        ]
        weekly_items = [
            StudyWeeklySummaryItem(
                week_start=wk,
                total_minutes=weekly_minutes[wk],
                session_count=weekly_counts[wk],
            )
            for wk in sorted(weekly_minutes.keys(), reverse=True)
        ]

        return StudySummaryResponse(
            total_minutes=total_minutes,
            total_hours=round(total_minutes / 60.0, 2),
            total_sessions=len(sessions),
            daily=daily_items,
            weekly=weekly_items,
        )
