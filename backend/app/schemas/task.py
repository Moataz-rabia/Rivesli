# =============================================================================
# Fichier: task.py
# Projet: Rivesli - Application de révision en français
# Description: Schéma Pydantic pour la création et la mise à jour d'une tâche de révision.
# =============================================================================
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TaskKind = Literal["resume", "qcm"]


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    due_at: datetime | None = None
    kind: TaskKind | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    due_at: datetime | None = None
    kind: TaskKind | None = None
    done: bool | None = None


class TaskOut(BaseModel):
    id: str
    title: str
    due_at: datetime | None = None
    kind: TaskKind | None = None
    done: bool = False
    created_at: datetime
    completed_at: datetime | None = None
