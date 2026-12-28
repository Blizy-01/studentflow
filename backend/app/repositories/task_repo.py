"""Repository for Task persistence with owner isolation, filtering, sorting, and pagination."""

import uuid
from datetime import datetime

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task, TaskPriority, TaskStatus


class TaskRepository:
    """Data access layer for user-owned tasks."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, task_id: uuid.UUID, owner_id: uuid.UUID) -> Task | None:
        result = await self.db.execute(
            select(Task).where(Task.id == task_id, Task.owner_id == owner_id)
        )
        return result.scalar_one_or_none()

    async def list_tasks(
        self,
        *,
        owner_id: uuid.UUID,
        page: int,
        page_size: int,
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        category: str | None = None,
        due_before: datetime | None = None,
        due_after: datetime | None = None,
        search: str | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple[list[Task], int]:
        filters = [Task.owner_id == owner_id]
        if status is not None:
            filters.append(Task.status == status.value)
        if priority is not None:
            filters.append(Task.priority == priority.value)
        if category is not None:
            filters.append(Task.category == category)
        if due_before is not None:
            filters.append(Task.due_date <= due_before)
        if due_after is not None:
            filters.append(Task.due_date >= due_after)
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))

        count_stmt = select(func.count(Task.id)).where(*filters)
        total = int((await self.db.execute(count_stmt)).scalar_one())

        sort_columns = {
            "created_at": Task.created_at,
            "updated_at": Task.updated_at,
            "due_date": Task.due_date,
            "priority": Task.priority,
            "status": Task.status,
            "title": Task.title,
        }
        col = sort_columns.get(sort_by, Task.created_at)
        order_fn = asc if sort_order.lower() == "asc" else desc

        stmt = (
            select(Task)
            .where(*filters)
            .order_by(order_fn(col), desc(Task.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = list((await self.db.execute(stmt)).scalars().all())
        return rows, total

    async def list_all_for_owner(self, owner_id: uuid.UUID) -> list[Task]:
        result = await self.db.execute(select(Task).where(Task.owner_id == owner_id))
        return list(result.scalars().all())

    async def create(
        self,
        *,
        owner_id: uuid.UUID,
        title: str,
        description: str | None,
        priority: TaskPriority,
        status: TaskStatus,
        category: str | None,
        due_date: datetime | None,
        completed_at: datetime | None,
    ) -> Task:
        task = Task(
            owner_id=owner_id,
            title=title,
            description=description,
            priority=priority.value,
            status=status.value,
            category=category,
            due_date=due_date,
            completed_at=completed_at,
        )
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def save(self, task: Task) -> Task:
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def delete(self, task: Task) -> None:
        await self.db.delete(task)
        await self.db.commit()
