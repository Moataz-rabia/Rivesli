# =============================================================================
# Fichier: auth.py
# Projet: Rivesli - Application de révision en français
# Description: Schéma Pydantic pour les modèles d'authentification (login, inscription).
# =============================================================================
from datetime import datetime

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    guest_token: str | None = None


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)
    guest_token: str | None = None


class UserOut(BaseModel):
    id: str
    is_guest: bool
    email: str | None = None
    created_at: datetime
    last_seen_at: datetime


class AuthOut(BaseModel):
    user: UserOut
    token: str


class MergeReport(BaseModel):
    summaries: int = 0
    quizzes: int = 0
    tasks: int = 0


class LoginOut(AuthOut):
    merged: MergeReport
