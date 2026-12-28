"""Analytics endpoints for daily, weekly, monthly summaries and productivity trends."""

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_analytics_service, get_current_user
from app.models.user import User
from app.schemas.analytics import PeriodAnalyticsSummary, ProductivityTrendsResponse
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get(
    "/daily",
    response_model=PeriodAnalyticsSummary,
    summary="Daily productivity overview",
)
async def get_daily_analytics(
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> PeriodAnalyticsSummary:
    """Compute today's productivity metrics in the user's timezone."""
    return await service.get_period_summary(
        owner_id=current_user.id,
        timezone_name=current_user.timezone,
        period="daily",
    )


@router.get(
    "/weekly",
    response_model=PeriodAnalyticsSummary,
    summary="Weekly productivity summary (last 7 days)",
)
async def get_weekly_analytics(
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> PeriodAnalyticsSummary:
    """Compute trailing 7-day productivity metrics in the user's timezone."""
    return await service.get_period_summary(
        owner_id=current_user.id,
        timezone_name=current_user.timezone,
        period="weekly",
    )


@router.get(
    "/monthly",
    response_model=PeriodAnalyticsSummary,
    summary="Monthly productivity summary (last 30 days)",
)
async def get_monthly_analytics(
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> PeriodAnalyticsSummary:
    """Compute trailing 30-day productivity metrics in the user's timezone."""
    return await service.get_period_summary(
        owner_id=current_user.id,
        timezone_name=current_user.timezone,
        period="monthly",
    )


@router.get(
    "/trends",
    response_model=ProductivityTrendsResponse,
    summary="Daily productivity trend time-series",
)
async def get_productivity_trends(
    days: int = Query(default=14, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> ProductivityTrendsResponse:
    """Return daily time-series buckets for study minutes, tasks completed, and habits."""
    return await service.get_trends(
        owner_id=current_user.id,
        timezone_name=current_user.timezone,
        days=days,
    )
