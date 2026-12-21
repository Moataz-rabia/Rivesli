# =============================================================================
# Fichier: tasks.py
# Projet: Rivesli - Application de révision en français
# Description: Routes API pour la gestion des tâches de révision (CRUD + statut).
# =============================================================================
from typing import Literal

from fastapi import APIRouter, Query, status

from ...schemas.task import TaskCreate, TaskOut, TaskUpdate
from ..deps import TaskServiceDep

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
async def list_tasks(service: TaskServiceDep, state: Literal["todo", "done", "all"] = Query("all")):
    return await service.list_tasks(state)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(body: TaskCreate, service: TaskServiceDep):
    return await service.create_task(body)


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(task_id: str, body: TaskUpdate, service: TaskServiceDep):
    return await service.update_task(task_id, body)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: str, service: TaskServiceDep):
    await service.delete_task(task_id)
