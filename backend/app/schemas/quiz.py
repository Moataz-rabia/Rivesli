# =============================================================================
# Fichier: quiz.py
# Projet: Rivesli - Application de révision en français
# Description: Schéma Pydantic pour les questions et réponses d'un QCM.
# =============================================================================
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

QuizStatus = Literal["en_cours", "pret", "echec"]
QuizErrorCode = Literal["service_ia_indisponible", "reponse_invalide", "resume_introuvable"]


class QuizQuestion(BaseModel):
    enonce: str
    choix: list[str] = Field(min_length=4, max_length=4)
    bonne_reponse: int = Field(ge=0, le=3)
    explication: str = ""


class QuizContent(BaseModel):
    titre: str
    questions: list[QuizQuestion] = Field(min_length=1, max_length=10)


class QuizOut(BaseModel):
    id: str
    summary_id: str
    titre: str
    status: QuizStatus
    error: str | None = None
    error_code: QuizErrorCode | None = None
    questions: list[QuizQuestion] = Field(default_factory=list)
    created_at: datetime
    best_score: int | None = None
    last_score: int | None = None
    last_answers: list[int | None] | None = None


class QuizSubmit(BaseModel):
    answers: list[int | None] = Field(default_factory=list)
