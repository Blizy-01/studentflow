"""Goals and milestones endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_current_user, get_goal_service
from app.models.goal import GoalStatus
from app.models.user import User
from app.schemas.goal import (
    GoalCreate,
    GoalResponse,
    GoalUpdate,
    MilestoneCreate,
    MilestoneResponse,
    MilestoneUpdate,
)
from app.services.goal_service import GoalService

router = APIRouter(prefix="/goals", tags=["Goals"])


@router.get("", response_model=list[GoalResponse], summary="List goals with milestone progress")
async def list_goals(
    status_filter: GoalStatus | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
) -> list[GoalResponse]:
    """Retrieve all goals owned by the authenticated user."""
    return await service.list_goals(owner_id=current_user.id, status=status_filter)


@router.post(
    "",
    response_model=GoalResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new goal",
)
async def create_goal(
    payload: GoalCreate,
    current_user: User = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
) -> GoalResponse:
    """Create a goal owned by the authenticated user."""
    return await service.create_goal(current_user.id, payload)


@router.get("/{goal_id}", response_model=GoalResponse, summary="Get a goal by ID")
async def get_goal(
    goal_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
) -> GoalResponse:
    """Retrieve a single goal with its milestones and progress."""
    return await service.get_goal(goal_id, current_user.id)


@router.patch("/{goal_id}", response_model=GoalResponse, summary="Update a goal")
async def update_goal(
    goal_id: uuid.UUID,
    payload: GoalUpdate,
    current_user: User = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
) -> GoalResponse:
    """Update goal details or status."""
    return await service.update_goal(goal_id, current_user.id, payload)


@router.delete(
    "/{goal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a goal",
)
async def delete_goal(
    goal_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
) -> None:
    """Delete a goal and its milestones."""
    await service.delete_goal(goal_id, current_user.id)


@router.post(
    "/{goal_id}/milestones",
    response_model=MilestoneResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a milestone to a goal",
)
async def add_milestone(
    goal_id: uuid.UUID,
    payload: MilestoneCreate,
    current_user: User = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
) -> MilestoneResponse:
    """Create a milestone under an owned goal."""
    milestone = await service.add_milestone(goal_id, current_user.id, payload)
    return MilestoneResponse.model_validate(milestone)


@router.patch(
    "/{goal_id}/milestones/{milestone_id}",
    response_model=MilestoneResponse,
    summary="Update or toggle a milestone",
)
async def update_milestone(
    goal_id: uuid.UUID,
    milestone_id: uuid.UUID,
    payload: MilestoneUpdate,
    current_user: User = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
) -> MilestoneResponse:
    """Update milestone title, position, or completion status."""
    milestone = await service.update_milestone(
        goal_id, milestone_id, current_user.id, payload
    )
    return MilestoneResponse.model_validate(milestone)


@router.delete(
    "/{goal_id}/milestones/{milestone_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a milestone",
)
async def delete_milestone(
    goal_id: uuid.UUID,
    milestone_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
) -> None:
    """Delete a milestone from an owned goal."""
    await service.delete_milestone(goal_id, milestone_id, current_user.id)
