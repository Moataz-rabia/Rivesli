# =============================================================================
# Fichier: task_service.py
# Projet: Rivesli - Application de révision en français
# Description: Service métier pour la gestion des tâches de révision (CRUD + statut).
# =============================================================================
from datetime import UTC, datetime
from typing import Literal

from ..core.exceptions import NotFoundError
from ..repositories.task_repository import TaskRepository
from ..schemas.task import TaskCreate, TaskUpdate


class TaskService:
    """Business rules. Knows nothing about HTTP or MongoDB details."""

    def __init__(self, repo: TaskRepository, *, owner_id: str):
        self._repo = repo
        self._owner_id = owner_id

    async def list_tasks(self, state: Literal["todo", "done", "all"] = "all") -> list[dict]:
        done = None if state == "all" else state == "done"
        return await self._repo.list(self._owner_id, done)

    async def create_task(self, data: TaskCreate) -> dict:
        now = datetime.now(UTC)
        return await self._repo.create(
            self._owner_id,
            data.model_dump() | {"done": False, "created_at": now, "completed_at": None},
        )

    async def update_task(self, task_id: str, data: TaskUpdate) -> dict:
        changes = data.model_dump(exclude_unset=True)
        if "done" in changes:
            changes["completed_at"] = datetime.now(UTC) if changes["done"] else None
        task = await self._repo.update(self._owner_id, task_id, changes)
        if task is None:
            raise NotFoundError("Tâche")
        return task

    async def delete_task(self, task_id: str) -> None:
        if not await self._repo.delete(self._owner_id, task_id):
            raise NotFoundError("Tâche")
