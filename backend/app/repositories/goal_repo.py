"""Repository for Goal and GoalMilestone persistence."""

import uuid
from datetime import date

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.goal import Goal, GoalMilestone, GoalStatus


class GoalRepository:
    """Data access layer for user-owned goals and milestones."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, goal_id: uuid.UUID, owner_id: uuid.UUID) -> Goal | None:
        result = await self.db.execute(
            select(Goal)
            .options(selectinload(Goal.milestones))
            .where(Goal.id == goal_id, Goal.owner_id == owner_id)
        )
        return result.scalar_one_or_none()

    async def list_goals(
        self, *, owner_id: uuid.UUID, status: GoalStatus | None = None
    ) -> list[Goal]:
        filters = [Goal.owner_id == owner_id]
        if status is not None:
            filters.append(Goal.status == status.value)
        stmt = (
            select(Goal)
            .options(selectinload(Goal.milestones))
            .where(*filters)
            .order_by(desc(Goal.created_at))
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def create_goal(
        self,
        *,
        owner_id: uuid.UUID,
        title: str,
        description: str | None,
        target_date: date | None,
        status: GoalStatus,
    ) -> Goal:
        goal = Goal(
            owner_id=owner_id,
            title=title,
            description=description,
            target_date=target_date,
            status=status.value,
        )
        self.db.add(goal)
        await self.db.commit()
        return await self.get_by_id(goal.id, owner_id)  # type: ignore[return-value]

    async def save_goal(self, goal: Goal) -> Goal:
        await self.db.commit()
        return await self.get_by_id(goal.id, goal.owner_id)  # type: ignore[return-value]

    async def delete_goal(self, goal: Goal) -> None:
        await self.db.delete(goal)
        await self.db.commit()

    async def get_milestone(
        self, milestone_id: uuid.UUID, goal_id: uuid.UUID
    ) -> GoalMilestone | None:
        result = await self.db.execute(
            select(GoalMilestone).where(
                GoalMilestone.id == milestone_id,
                GoalMilestone.goal_id == goal_id,
            )
        )
        return result.scalar_one_or_none()

    async def create_milestone(
        self, *, goal_id: uuid.UUID, title: str, position: int
    ) -> GoalMilestone:
        milestone = GoalMilestone(goal_id=goal_id, title=title, position=position)
        self.db.add(milestone)
        await self.db.commit()
        await self.db.refresh(milestone)
        return milestone

    async def save_milestone(self, milestone: GoalMilestone) -> GoalMilestone:
        await self.db.commit()
        await self.db.refresh(milestone)
        return milestone

    async def delete_milestone(self, milestone: GoalMilestone) -> None:
        await self.db.delete(milestone)
        await self.db.commit()
