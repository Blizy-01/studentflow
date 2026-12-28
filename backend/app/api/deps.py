"""FastAPI dependency injection providers for authentication and services."""

import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.repositories.goal_repo import GoalRepository
from app.repositories.habit_repo import HabitRepository
from app.repositories.study_repo import StudySessionRepository
from app.repositories.task_repo import TaskRepository
from app.repositories.user_repo import UserRepository
from app.services.analytics_service import AnalyticsService
from app.services.auth_service import AuthService
from app.services.goal_service import GoalService
from app.services.habit_service import HabitService
from app.services.study_service import StudySessionService
from app.services.task_service import TaskService

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Authenticate Bearer JWT access token and return the active User."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing bearer authentication token.")

    payload = decode_token(credentials.credentials, expected_type="access")
    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise UnauthorizedError("Invalid token subject.") from exc

    user = await UserRepository(db).get_by_id(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User account not found or inactive.")
    return user


def get_auth_service(db: AsyncSession = Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db))


def get_task_service(db: AsyncSession = Depends(get_db)) -> TaskService:
    return TaskService(TaskRepository(db))


def get_study_service(db: AsyncSession = Depends(get_db)) -> StudySessionService:
    return StudySessionService(StudySessionRepository(db))


def get_habit_service(db: AsyncSession = Depends(get_db)) -> HabitService:
    return HabitService(HabitRepository(db))


def get_goal_service(db: AsyncSession = Depends(get_db)) -> GoalService:
    return GoalService(GoalRepository(db))


def get_analytics_service(db: AsyncSession = Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(
        task_repo=TaskRepository(db),
        study_repo=StudySessionRepository(db),
        habit_repo=HabitRepository(db),
        goal_repo=GoalRepository(db),
    )
