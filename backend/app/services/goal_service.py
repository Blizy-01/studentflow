"""Goals and milestones business logic with strict progress calculation."""

import uuid
from datetime import UTC, datetime

from app.core.exceptions import NotFoundError
from app.models.goal import Goal, GoalMilestone, GoalStatus
from app.repositories.goal_repo import GoalRepository
from app.schemas.goal import (
    GoalCreate,
    GoalResponse,
    GoalUpdate,
    MilestoneCreate,
    MilestoneResponse,
    MilestoneUpdate,
)


def calculate_goal_progress(milestones: list[GoalMilestone]) -> tuple[int, int, float]:
    """Return (total_milestones, completed_milestones, progress_percentage)."""
    total = len(milestones)
    if total == 0:
        return 0, 0, 0.0
    completed = sum(1 for m in milestones if m.is_completed)
    percentage = round((completed / total) * 100.0, 1)
    return total, completed, percentage


class GoalService:
    """Handles goal and milestone lifecycle and progress calculation."""

    def __init__(self, goal_repo: GoalRepository) -> None:
        self.goal_repo = goal_repo

    @staticmethod
    def _to_response(goal: Goal) -> GoalResponse:
        total, completed, percentage = calculate_goal_progress(goal.milestones)
        return GoalResponse(
            id=goal.id,
            owner_id=goal.owner_id,
            title=goal.title,
            description=goal.description,
            target_date=goal.target_date,
            status=GoalStatus(goal.status),
            created_at=goal.created_at,
            updated_at=goal.updated_at,
            milestones=[MilestoneResponse.model_validate(m) for m in goal.milestones],
            total_milestones=total,
            completed_milestones=completed,
            progress_percentage=percentage,
        )

    async def create_goal(self, owner_id: uuid.UUID, payload: GoalCreate) -> GoalResponse:
        goal = await self.goal_repo.create_goal(
            owner_id=owner_id,
            title=payload.title.strip(),
            description=payload.description,
            target_date=payload.target_date,
            status=payload.status,
        )
        return self._to_response(goal)

    async def get_goal(self, goal_id: uuid.UUID, owner_id: uuid.UUID) -> GoalResponse:
        goal = await self.goal_repo.get_by_id(goal_id, owner_id)
        if goal is None:
            raise NotFoundError("Goal not found.")
        return self._to_response(goal)

    async def list_goals(
        self, *, owner_id: uuid.UUID, status: GoalStatus | None = None
    ) -> list[GoalResponse]:
        goals = await self.goal_repo.list_goals(owner_id=owner_id, status=status)
        return [self._to_response(g) for g in goals]

    async def update_goal(
        self, goal_id: uuid.UUID, owner_id: uuid.UUID, payload: GoalUpdate
    ) -> GoalResponse:
        goal = await self.goal_repo.get_by_id(goal_id, owner_id)
        if goal is None:
            raise NotFoundError("Goal not found.")

        updates = payload.model_dump(exclude_unset=True)
        if "title" in updates and updates["title"] is not None:
            goal.title = updates["title"].strip()
        if "description" in updates:
            goal.description = updates["description"]
        if "target_date" in updates:
            goal.target_date = updates["target_date"]
        if "status" in updates and updates["status"] is not None:
            goal.status = updates["status"].value

        saved = await self.goal_repo.save_goal(goal)
        return self._to_response(saved)

    async def delete_goal(self, goal_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        goal = await self.goal_repo.get_by_id(goal_id, owner_id)
        if goal is None:
            raise NotFoundError("Goal not found.")
        await self.goal_repo.delete_goal(goal)

    async def add_milestone(
        self, goal_id: uuid.UUID, owner_id: uuid.UUID, payload: MilestoneCreate
    ) -> GoalMilestone:
        goal = await self.goal_repo.get_by_id(goal_id, owner_id)
        if goal is None:
            raise NotFoundError("Goal not found.")
        return await self.goal_repo.create_milestone(
            goal_id=goal.id, title=payload.title.strip(), position=payload.position
        )

    async def update_milestone(
        self,
        goal_id: uuid.UUID,
        milestone_id: uuid.UUID,
        owner_id: uuid.UUID,
        payload: MilestoneUpdate,
    ) -> GoalMilestone:
        goal = await self.goal_repo.get_by_id(goal_id, owner_id)
        if goal is None:
            raise NotFoundError("Goal not found.")

        milestone = await self.goal_repo.get_milestone(milestone_id, goal.id)
        if milestone is None:
            raise NotFoundError("Milestone not found.")

        updates = payload.model_dump(exclude_unset=True)
        if "title" in updates and updates["title"] is not None:
            milestone.title = updates["title"].strip()
        if "position" in updates and updates["position"] is not None:
            milestone.position = updates["position"]
        if "is_completed" in updates and updates["is_completed"] is not None:
            completed = updates["is_completed"]
            milestone.is_completed = completed
            milestone.completed_at = datetime.now(UTC) if completed else None

        return await self.goal_repo.save_milestone(milestone)

    async def delete_milestone(
        self, goal_id: uuid.UUID, milestone_id: uuid.UUID, owner_id: uuid.UUID
    ) -> None:
        goal = await self.goal_repo.get_by_id(goal_id, owner_id)
        if goal is None:
            raise NotFoundError("Goal not found.")

        milestone = await self.goal_repo.get_milestone(milestone_id, goal.id)
        if milestone is None:
            raise NotFoundError("Milestone not found.")
        await self.goal_repo.delete_milestone(milestone)
