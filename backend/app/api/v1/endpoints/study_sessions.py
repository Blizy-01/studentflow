"""Study session endpoints."""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_current_user, get_study_service
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.study_session import (
    StudySessionCreate,
    StudySessionResponse,
    StudySessionUpdate,
    StudySummaryResponse,
)
from app.services.study_service import StudySessionService

router = APIRouter(prefix="/study-sessions", tags=["Study Sessions"])


@router.get(
    "",
    response_model=PaginatedResponse[StudySessionResponse],
    summary="List study sessions with pagination and filtering",
)
async def list_sessions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    subject: str | None = Query(default=None),
    start_from: datetime | None = Query(default=None),
    start_to: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: StudySessionService = Depends(get_study_service),
) -> PaginatedResponse[StudySessionResponse]:
    """Retrieve paginated study sessions for the authenticated user."""
    return await service.list_sessions(
        owner_id=current_user.id,
        page=page,
        page_size=page_size,
        subject=subject,
        start_from=start_from,
        start_to=start_to,
    )


@router.get(
    "/summary",
    response_model=StudySummaryResponse,
    summary="Get total, daily, and weekly study duration summaries",
)
async def get_study_summary(
    subject: str | None = Query(default=None),
    start_from: datetime | None = Query(default=None),
    start_to: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: StudySessionService = Depends(get_study_service),
) -> StudySummaryResponse:
    """Aggregate study duration in the user's preferred timezone."""
    return await service.get_summary(
        owner_id=current_user.id,
        timezone_name=current_user.timezone,
        subject=subject,
        start_from=start_from,
        start_to=start_to,
    )


@router.post(
    "",
    response_model=StudySessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Log a new study session",
)
async def create_session(
    payload: StudySessionCreate,
    current_user: User = Depends(get_current_user),
    service: StudySessionService = Depends(get_study_service),
) -> StudySessionResponse:
    """Create a validated study session."""
    record = await service.create_session(current_user.id, payload)
    return StudySessionResponse.model_validate(record)


@router.get(
    "/{session_id}",
    response_model=StudySessionResponse,
    summary="Get a study session by ID",
)
async def get_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: StudySessionService = Depends(get_study_service),
) -> StudySessionResponse:
    """Retrieve a single study session owned by the authenticated user."""
    record = await service.get_session(session_id, current_user.id)
    return StudySessionResponse.model_validate(record)


@router.patch(
    "/{session_id}",
    response_model=StudySessionResponse,
    summary="Update a study session",
)
async def update_session(
    session_id: uuid.UUID,
    payload: StudySessionUpdate,
    current_user: User = Depends(get_current_user),
    service: StudySessionService = Depends(get_study_service),
) -> StudySessionResponse:
    """Update study session details with duration validation."""
    record = await service.update_session(session_id, current_user.id, payload)
    return StudySessionResponse.model_validate(record)


@router.delete(
    "/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a study session",
)
async def delete_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: StudySessionService = Depends(get_study_service),
) -> None:
    """Delete a study session owned by the authenticated user."""
    await service.delete_session(session_id, current_user.id)
