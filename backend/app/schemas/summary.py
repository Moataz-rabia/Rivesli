# =============================================================================
# Fichier: summary.py
# Projet: Rivesli - Application de révision en français
# Description: Schéma Pydantic représentant la fiche de résumé générée à partir d'un PDF.
# =============================================================================
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

SummaryStatus = Literal["en_cours", "pret", "echec"]
SummaryErrorCode = Literal[
    "pdf_invalide",
    "pdf_scanne",
    "pdf_trop_long",
    "service_ia_indisponible",
    "reponse_invalide",
]


class Notion(BaseModel):
    titre: str
    explication: str = ""
    points: list[str] = Field(default_factory=list)
    astuce: str | None = None


class Section(BaseModel):
    titre: str
    notions: list[Notion] = Field(default_factory=list)


class Fiche(BaseModel):
    titre: str
    matiere: str = ""
    chapitres: list[str] = Field(default_factory=list)
    sections: list[Section] = Field(default_factory=list)
    pieges_frequents: list[str] = Field(default_factory=list)
    checklist: list[str] = Field(default_factory=list)


class SummaryOut(BaseModel):
    id: str
    titre: str
    source_filename: str
    status: SummaryStatus
    error: str | None = None
    error_code: SummaryErrorCode | None = None
    fiche: Fiche | None = None
    created_at: datetime
    completed_at: datetime | None = None
    last_opened_at: datetime | None = None
