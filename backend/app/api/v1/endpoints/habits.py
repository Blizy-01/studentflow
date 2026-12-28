"""Habit tracking and completion endpoints."""

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_current_user, get_habit_service
from app.models.user import User
from app.schemas.habit import (
    HabitCompletionRequest,
    HabitCompletionResponse,
    HabitCreate,
    HabitResponse,
    HabitUpdate,
)
from app.services.habit_service import HabitService

router = APIRouter(prefix="/habits", tags=["Habits"])


@router.get("", response_model=list[HabitResponse], summary="List habits with streak metrics")
async def list_habits(
    include_archived: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    service: HabitService = Depends(get_habit_service),
) -> list[HabitResponse]:
    """Retrieve user's habits along with current streak, longest streak, and consistency %."""
    return await service.list_habits(
        owner_id=current_user.id,
        timezone_name=current_user.timezone,
        include_archived=include_archived,
    )


@router.post(
    "",
    response_model=HabitResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new habit",
)
async def create_habit(
    payload: HabitCreate,
    current_user: User = Depends(get_current_user),
    service: HabitService = Depends(get_habit_service),
) -> HabitResponse:
    """Create a recurring habit with daily, weekly, or custom day frequency."""
    return await service.create_habit(current_user.id, payload, current_user.timezone)


@router.get("/{habit_id}", response_model=HabitResponse, summary="Get a habit by ID")
async def get_habit(
    habit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: HabitService = Depends(get_habit_service),
) -> HabitResponse:
    """Retrieve a single habit with computed streak metrics."""
    return await service.get_habit(habit_id, current_user.id, current_user.timezone)


@router.patch("/{habit_id}", response_model=HabitResponse, summary="Update a habit")
async def update_habit(
    habit_id: uuid.UUID,
    payload: HabitUpdate,
    current_user: User = Depends(get_current_user),
    service: HabitService = Depends(get_habit_service),
) -> HabitResponse:
    """Edit habit details, frequency, or archive status."""
    return await service.update_habit(
        habit_id, current_user.id, payload, current_user.timezone
    )


@router.delete(
    "/{habit_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a habit",
)
async def delete_habit(
    habit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: HabitService = Depends(get_habit_service),
) -> None:
    """Delete a habit and all of its completion records."""
    await service.delete_habit(habit_id, current_user.id)


@router.post(
    "/{habit_id}/completions",
    response_model=HabitCompletionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record a habit completion for a local calendar date",
)
async def record_completion(
    habit_id: uuid.UUID,
    payload: HabitCompletionRequest | None = None,
    current_user: User = Depends(get_current_user),
    service: HabitService = Depends(get_habit_service),
) -> HabitCompletionResponse:
    """Mark a habit completed for today (in user's timezone) or a specified past date."""
    completed_date = payload.completed_date if payload else None
    record = await service.record_completion(
        habit_id=habit_id,
        owner_id=current_user.id,
        timezone_name=current_user.timezone,
        completed_date=completed_date,
    )
    return HabitCompletionResponse.model_validate(record)


@router.delete(
    "/{habit_id}/completions/{completed_date}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a habit completion record for a date",
)
async def remove_completion(
    habit_id: uuid.UUID,
    completed_date: date,
    current_user: User = Depends(get_current_user),
    service: HabitService = Depends(get_habit_service),
) -> None:
    """Unmark a habit completion for a specific date."""
    await service.remove_completion(
        habit_id=habit_id,
        owner_id=current_user.id,
        completed_date=completed_date,
    )


@router.get(
    "/{habit_id}/completions",
    response_model=list[HabitCompletionResponse],
    summary="List completion history for a habit",
)
async def list_completions(
    habit_id: uuid.UUID,
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: HabitService = Depends(get_habit_service),
) -> list[HabitCompletionResponse]:
    """Retrieve completion history for a habit."""
    records = await service.list_completions(
        habit_id=habit_id,
        owner_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
    )
    return [HabitCompletionResponse.model_validate(r) for r in records]
