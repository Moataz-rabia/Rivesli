# =============================================================================
# Fichier: quiz_service.py
# Projet: Rivesli - Application de révision en français
# Description: Service métier pour la génération de QCM à partir des fiches de résumé.
# =============================================================================
import logging
import time
from datetime import UTC, datetime

from ..clients.ai_client import AIClient
from ..core.exceptions import BadRequestError, DomainError, NotFoundError
from ..repositories.quiz_repository import QuizRepository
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


class QuizService:
    def __init__(
        self,
        repo: QuizRepository,
        summary_repo: SummaryRepository,
        ai_client: AIClient | None = None,
        *,
        owner_id: str | None = None,
        is_guest: bool = False,
        quota_service: QuotaService | None = None,
    ):
        self._repo = repo
        self._summaries = summary_repo
        self._ai = ai_client or AIClient()
        self._owner_id = owner_id
        self._is_guest = is_guest
        self._quota = quota_service

    def _require_owner(self) -> str:
        if self._owner_id is None:
            raise RuntimeError("owner_id est requis pour cette opération.")
        return self._owner_id

    async def list_quizzes(self, summary_id: str | None = None) -> list[dict]:
        return await self._repo.list(self._require_owner(), summary_id=summary_id)

    async def get_quiz(self, quiz_id: str) -> dict:
        quiz = await self._repo.get(self._require_owner(), quiz_id)
        if quiz is None:
            raise NotFoundError("QCM")
        return quiz

    async def create_for_summary(self, summary_id: str) -> dict:
        owner_id = self._require_owner()
        summary = await self._summaries.get(owner_id, summary_id)
        if summary is None:
            raise NotFoundError("Résumé")
        if summary.get("status") != "pret" or not summary.get("fiche"):
            raise BadRequestError("La fiche doit être prête avant de générer un QCM.")
        if self._quota:
            await self._quota.check(owner_id, self._is_guest)
        return await self._repo.create(
            owner_id,
            {
                "summary_id": summary_id,
                "titre": summary.get("titre") or "QCM",
                "status": "en_cours",
                "error": None,
                "error_code": None,
                "questions": [],
                "created_at": datetime.now(UTC),
                "best_score": None,
                "last_score": None,
                "last_answers": None,
            },
        )

    async def generate_quiz(self, quiz_id: str) -> None:
        owner_id = self._require_owner()
        quiz = await self._repo.get(owner_id, quiz_id)
        if quiz is None:
            logger.warning("generation qcm ignoree", extra={"summary_id": quiz_id})
            return
        summary = await self._summaries.get(owner_id, quiz["summary_id"])
        if summary is None or not summary.get("fiche"):
            await self._fail(quiz_id, BadRequestError("La fiche source est introuvable."))
            return
        started = time.perf_counter()
        try:
            content = await self._ai.generate_quiz(summary["fiche"], summary_id=quiz["summary_id"])
        except DomainError as exc:
            await self._fail(quiz_id, exc)
            return
        _log_step("generation qcm", started, quiz["summary_id"])
        await self._repo.update(
            owner_id,
            quiz_id,
            {
                "status": "pret",
                "error": None,
                "error_code": None,
                "titre": content.get("titre") or quiz["titre"],
                "questions": content.get("questions") or [],
            },
        )

    async def submit(self, quiz_id: str, answers: list[int | None]) -> dict:
        quiz = await self.get_quiz(quiz_id)
        if quiz.get("status") != "pret":
            raise BadRequestError("Le QCM n'est pas prêt.")
        questions = quiz.get("questions") or []
        score = 0
        normalized: list[int | None] = []
        for index, question in enumerate(questions):
            answer = answers[index] if index < len(answers) else None
            if not isinstance(answer, int) or answer < 0 or answer > 3:
                answer = None
            normalized.append(answer)
            if answer == question.get("bonne_reponse"):
                score += 1
        best = quiz.get("best_score")
        changes = {
            "last_score": score,
            "last_answers": normalized,
            "best_score": score if best is None else max(best, score),
        }
        updated = await self._repo.update(self._owner_id, quiz_id, changes)
        return updated or (quiz | changes)

    async def delete_quiz(self, quiz_id: str) -> None:
        quiz = await self._repo.delete(self._require_owner(), quiz_id)
        if quiz is None:
            raise NotFoundError("QCM")

    async def _fail(self, quiz_id: str, exc: Exception) -> None:
        if isinstance(exc, DomainError):
            message = str(exc)
            code = exc.code
        else:
            message = str(exc) or "Échec de génération du QCM."
            code = None
        await self._repo.update(
            self._require_owner(),
            quiz_id,
            {"status": "echec", "error": message, "error_code": code, "questions": []},
        )
