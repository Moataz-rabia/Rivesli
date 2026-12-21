# =============================================================================
# Fichier: summary_service.py
# Projet: Rivesli - Application de révision en français
# Description: Service métier pour la génération de fiches de résumé à partir de cours PDF.
# =============================================================================
import asyncio
import logging
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from ..clients import pdf_storage
from ..clients.ai_client import AIClient
from ..clients.pdf_extractor import extract_text
from ..core.config import settings
from ..core.exceptions import BadRequestError, DomainError, NotFoundError, PdfTooLongError
from ..repositories.summary_repository import SummaryRepository
from .quota_service import QuotaService

logger = logging.getLogger(__name__)


def _log_step(step: str, started: float, summary_id: str | None, ok: bool = True) -> None:
    logger.info(
        "generation etape",
        extra={
            "summary_id": summary_id,
            "etape": step,
            "duree_ms": round((time.perf_counter() - started) * 1000, 1),
            "succes": ok,
        },
    )


class SummaryService:
    def __init__(
        self,
        repo: SummaryRepository,
        ai_client: AIClient | None = None,
        *,
        owner_id: str | None = None,
        is_guest: bool = False,
        quota_service: QuotaService | None = None,
    ):
        self._repo = repo
        self._ai = ai_client or AIClient()
        self._owner_id = owner_id
        self._is_guest = is_guest
        self._quota = quota_service

    def _require_owner(self) -> str:
        if self._owner_id is None:
            raise RuntimeError("owner_id est requis pour cette opération.")
        return self._owner_id

    async def list_summaries(self) -> list[dict]:
        return await self._repo.list(self._require_owner())

    async def get_summary(self, summary_id: str) -> dict:
        summary = await self._repo.get(self._require_owner(), summary_id)
        if summary is None:
            raise NotFoundError("Résumé")
        return summary

    async def mark_opened(self, summary_id: str) -> dict:
        summary = await self.get_summary(summary_id)
        return await self._repo.update(
            self._owner_id, summary_id, {"last_opened_at": datetime.now(UTC)}
        ) or summary

    async def create_from_pdf(self, filename: str, content_type: str | None, data: bytes) -> dict:
        if not filename or not filename.lower().endswith(".pdf"):
            raise BadRequestError("Le fichier doit être un PDF (.pdf).")
        if content_type not in (None, "", "application/pdf", "application/octet-stream"):
            raise BadRequestError("Type de fichier invalide (PDF requis).")
        if not data:
            raise BadRequestError("Le fichier PDF est vide.")
        max_bytes = settings.upload_max_mb * 1024 * 1024
        if len(data) > max_bytes:
            raise PdfTooLongError(f"Le PDF dépasse la taille maximale ({settings.upload_max_mb} Mo).")
        if self._quota:
            await self._quota.check(self._require_owner(), self._is_guest)

        stored_name = f"{uuid.uuid4().hex}.pdf"
        await pdf_storage.save(stored_name, data)

        return await self._repo.create(
            self._require_owner(),
            {
                "titre": Path(filename).stem or "Résumé",
                "source_filename": Path(filename).name,
                "stored_name": stored_name,
                "status": "en_cours",
                "error": None,
                "error_code": None,
                "fiche": None,
                "created_at": datetime.now(UTC),
                "completed_at": None,
                "last_opened_at": None,
            },
        )

    async def generate_summary(self, summary_id: str) -> None:
        owner_id = self._require_owner()
        summary = await self._repo.get(owner_id, summary_id)
        if summary is None:
            logger.warning("generation ignoree", extra={"summary_id": summary_id})
            return

        stored_name = summary.get("stored_name")
        if not stored_name or not await pdf_storage.exists(stored_name):
            await self._fail(summary_id, BadRequestError("Le PDF source est introuvable."))
            return

        data = await pdf_storage.read(stored_name)
        started = time.perf_counter()
        try:
            text = await asyncio.to_thread(extract_text, data)
        except DomainError as exc:
            _log_step("extraction", started, summary_id, False)
            await self._fail(summary_id, exc)
            return
        except (OSError, TypeError, ValueError) as exc:
            _log_step("extraction", started, summary_id, False)
            await self._fail(summary_id, exc)
            return
        _log_step("extraction", started, summary_id)

        try:
            fiche_data = await self._ai.generate_summary(
                text,
                summary.get("source_filename") or "",
                summary_id=summary_id,
            )
        except DomainError as exc:
            await self._fail(summary_id, exc)
            return

        updated = await self._repo.update(
            owner_id,
            summary_id,
            {
                "status": "pret",
                "error": None,
                "error_code": None,
                "fiche": fiche_data,
                "completed_at": datetime.now(UTC),
                "titre": (fiche_data.get("titre") if isinstance(fiche_data, dict) else None)
                or summary["titre"],
            },
        )
        if updated is None:
            logger.info("generation annulee", extra={"summary_id": summary_id})

    async def recover_stale_summaries(self) -> int:
        cutoff = datetime.now(UTC) - timedelta(minutes=settings.stale_summary_minutes)
        message = (
            "La génération a été interrompue (plus de "
            f"{settings.stale_summary_minutes} minutes sans résultat). Réessaie avec un nouveau PDF."
        )
        return await self._repo.fail_stale(
            cutoff,
            {"status": "echec", "error": message, "error_code": None, "fiche": None},
        )

    async def _fail(self, summary_id: str, exc: Exception) -> None:
        if isinstance(exc, DomainError):
            message = str(exc)
            code = exc.code
        else:
            message = str(exc) or "Échec de génération du résumé."
            code = None
        await self._repo.update(
            self._require_owner(),
            summary_id,
            {"status": "echec", "error": message, "error_code": code, "fiche": None},
        )

    async def delete_summary(self, summary_id: str) -> None:
        owner_id = self._require_owner()
        summary = await self._repo.delete(owner_id, summary_id)
        if summary is None:
            raise NotFoundError("Résumé")
        stored_name = summary.get("stored_name")
        if stored_name:
            await pdf_storage.delete(stored_name)
