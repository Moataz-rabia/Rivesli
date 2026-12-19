from pydantic import BaseModel, Field

from .summary import SummaryOut
from .task import TaskOut


class HomeObjectif(BaseModel):
    fait: int
    objectif: int


class HomeOut(BaseModel):
    objectif: HomeObjectif
    continuer: SummaryOut | None = None
    taches_du_jour: list[TaskOut] = Field(default_factory=list)
