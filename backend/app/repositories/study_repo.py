"""Repository for StudySession persistence."""

import uuid
from datetime import datetime

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.study_session import StudySession


class StudySessionRepository:
    """Data access layer for user-owned study sessions."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(
        self, session_id: uuid.UUID, owner_id: uuid.UUID
    ) -> StudySession | None:
        result = await self.db.execute(
            select(StudySession).where(
                StudySession.id == session_id,
                StudySession.owner_id == owner_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_sessions(
        self,
        *,
        owner_id: uuid.UUID,
        page: int,
        page_size: int,
        subject: str | None = None,
        start_from: datetime | None = None,
        start_to: datetime | None = None,
    ) -> tuple[list[StudySession], int]:
        filters = [StudySession.owner_id == owner_id]
        if subject:
            filters.append(StudySession.subject.ilike(f"%{subject.strip()}%"))
        if start_from is not None:
            filters.append(StudySession.started_at >= start_from)
        if start_to is not None:
            filters.append(StudySession.started_at <= start_to)

        count_stmt = select(func.count(StudySession.id)).where(*filters)
        total = int((await self.db.execute(count_stmt)).scalar_one())

        stmt = (
            select(StudySession)
            .where(*filters)
            .order_by(desc(StudySession.started_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = list((await self.db.execute(stmt)).scalars().all())
        return rows, total

    async def list_in_range(
        self,
        *,
        owner_id: uuid.UUID,
        subject: str | None = None,
        start_from: datetime | None = None,
        start_to: datetime | None = None,
    ) -> list[StudySession]:
        filters = [StudySession.owner_id == owner_id]
        if subject:
            filters.append(StudySession.subject.ilike(f"%{subject.strip()}%"))
        if start_from is not None:
            filters.append(StudySession.started_at >= start_from)
        if start_to is not None:
            filters.append(StudySession.started_at <= start_to)

        stmt = select(StudySession).where(*filters).order_by(desc(StudySession.started_at))
        return list((await self.db.execute(stmt)).scalars().all())

    async def create(
        self,
        *,
        owner_id: uuid.UUID,
        subject: str,
        notes: str | None,
        started_at: datetime,
        ended_at: datetime | None,
        duration_minutes: int,
    ) -> StudySession:
        record = StudySession(
            owner_id=owner_id,
            subject=subject,
            notes=notes,
            started_at=started_at,
            ended_at=ended_at,
            duration_minutes=duration_minutes,
        )
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def save(self, record: StudySession) -> StudySession:
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def delete(self, record: StudySession) -> None:
        await self.db.delete(record)
        await self.db.commit()
