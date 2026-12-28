"""Repository for Habit and HabitCompletion persistence."""

import uuid
from datetime import date

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.habit import Habit, HabitCompletion, HabitFrequency


class HabitRepository:
    """Data access layer for user-owned habits and completion records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, habit_id: uuid.UUID, owner_id: uuid.UUID) -> Habit | None:
        result = await self.db.execute(
            select(Habit)
            .options(selectinload(Habit.completions))
            .where(Habit.id == habit_id, Habit.owner_id == owner_id)
        )
        return result.scalar_one_or_none()

    async def list_habits(
        self, *, owner_id: uuid.UUID, include_archived: bool = False
    ) -> list[Habit]:
        filters = [Habit.owner_id == owner_id]
        if not include_archived:
            filters.append(Habit.is_archived.is_(False))
        stmt = (
            select(Habit)
            .options(selectinload(Habit.completions))
            .where(*filters)
            .order_by(desc(Habit.created_at))
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def create(
        self,
        *,
        owner_id: uuid.UUID,
        title: str,
        description: str | None,
        frequency_type: HabitFrequency,
        target_days: list[int] | None,
        target_per_week: int,
    ) -> Habit:
        habit = Habit(
            owner_id=owner_id,
            title=title,
            description=description,
            frequency_type=frequency_type.value,
            target_days=target_days,
            target_per_week=target_per_week,
        )
        self.db.add(habit)
        await self.db.commit()
        return await self.get_by_id(habit.id, owner_id)  # type: ignore[return-value]

    async def save(self, habit: Habit) -> Habit:
        await self.db.commit()
        return await self.get_by_id(habit.id, habit.owner_id)  # type: ignore[return-value]

    async def delete(self, habit: Habit) -> None:
        await self.db.delete(habit)
        await self.db.commit()

    async def get_completion(
        self, habit_id: uuid.UUID, owner_id: uuid.UUID, completed_date: date
    ) -> HabitCompletion | None:
        result = await self.db.execute(
            select(HabitCompletion).where(
                HabitCompletion.habit_id == habit_id,
                HabitCompletion.owner_id == owner_id,
                HabitCompletion.completed_date == completed_date,
            )
        )
        return result.scalar_one_or_none()

    async def add_completion(
        self, *, habit_id: uuid.UUID, owner_id: uuid.UUID, completed_date: date
    ) -> HabitCompletion:
        record = HabitCompletion(
            habit_id=habit_id,
            owner_id=owner_id,
            completed_date=completed_date,
        )
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def delete_completion(self, record: HabitCompletion) -> None:
        await self.db.delete(record)
        await self.db.commit()

    async def list_completions(
        self,
        *,
        habit_id: uuid.UUID,
        owner_id: uuid.UUID,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[HabitCompletion]:
        filters = [
            HabitCompletion.habit_id == habit_id,
            HabitCompletion.owner_id == owner_id,
        ]
        if start_date is not None:
            filters.append(HabitCompletion.completed_date >= start_date)
        if end_date is not None:
            filters.append(HabitCompletion.completed_date <= end_date)
        stmt = (
            select(HabitCompletion)
            .where(*filters)
            .order_by(desc(HabitCompletion.completed_date))
        )
        return list((await self.db.execute(stmt)).scalars().all())
