"""Task management business logic."""

import uuid
from datetime import UTC, datetime

from app.core.exceptions import NotFoundError
from app.models.task import Task, TaskPriority, TaskStatus
from app.repositories.task_repo import TaskRepository
from app.schemas.common import PaginatedResponse
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate


class TaskService:
    """Handles task creation, updates, completion lifecycle, and owner-scoped queries."""

    def __init__(self, task_repo: TaskRepository) -> None:
        self.task_repo = task_repo

    async def create_task(self, owner_id: uuid.UUID, payload: TaskCreate) -> Task:
        completed_at = datetime.now(UTC) if payload.status == TaskStatus.COMPLETED else None
        return await self.task_repo.create(
            owner_id=owner_id,
            title=payload.title.strip(),
            description=payload.description,
            priority=payload.priority,
            status=payload.status,
            category=payload.category.strip() if payload.category else None,
            due_date=payload.due_date,
            completed_at=completed_at,
        )

    async def get_task(self, task_id: uuid.UUID, owner_id: uuid.UUID) -> Task:
        task = await self.task_repo.get_by_id(task_id, owner_id)
        if task is None:
            raise NotFoundError("Task not found.")
        return task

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
    ) -> PaginatedResponse[TaskResponse]:
        rows, total = await self.task_repo.list_tasks(
            owner_id=owner_id,
            page=page,
            page_size=page_size,
            status=status,
            priority=priority,
            category=category,
            due_before=due_before,
            due_after=due_after,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        items = [TaskResponse.model_validate(row) for row in rows]
        return PaginatedResponse.create(
            items=items, total=total, page=page, page_size=page_size
        )

    async def update_task(
        self, task_id: uuid.UUID, owner_id: uuid.UUID, payload: TaskUpdate
    ) -> Task:
        task = await self.get_task(task_id, owner_id)
        updates = payload.model_dump(exclude_unset=True)

        if "title" in updates and updates["title"] is not None:
            task.title = updates["title"].strip()
        if "description" in updates:
            task.description = updates["description"]
        if "priority" in updates and updates["priority"] is not None:
            task.priority = updates["priority"].value
        if "category" in updates:
            cat = updates["category"]
            task.category = cat.strip() if cat else None
        if "due_date" in updates:
            task.due_date = updates["due_date"]
        if "status" in updates and updates["status"] is not None:
            new_status: TaskStatus = updates["status"]
            was_completed = task.status == TaskStatus.COMPLETED.value
            task.status = new_status.value
            if new_status == TaskStatus.COMPLETED and not was_completed:
                task.completed_at = datetime.now(UTC)
            elif new_status != TaskStatus.COMPLETED:
                task.completed_at = None

        return await self.task_repo.save(task)

    async def delete_task(self, task_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        task = await self.get_task(task_id, owner_id)
        await self.task_repo.delete(task)
