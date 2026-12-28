"""Shared Pydantic schemas for pagination and system health."""

from math import ceil

from pydantic import BaseModel, Field


class PaginatedResponse[T](BaseModel):
    """Standard paginated response envelope."""

    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total_pages: int = Field(ge=0)

    @classmethod
    def create(
        cls, *, items: list[T], total: int, page: int, page_size: int
    ) -> "PaginatedResponse[T]":
        """Construct a paginated response calculating total_pages."""
        total_pages = ceil(total / page_size) if total > 0 else 0
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    database: str
    app: str
    version: str
