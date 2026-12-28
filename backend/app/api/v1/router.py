"""API v1 router aggregating all domain endpoint routers."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    analytics,
    auth,
    goals,
    habits,
    health,
    study_sessions,
    tasks,
    users,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(tasks.router)
api_v1_router.include_router(study_sessions.router)
api_v1_router.include_router(habits.router)
api_v1_router.include_router(goals.router)
api_v1_router.include_router(analytics.router)
