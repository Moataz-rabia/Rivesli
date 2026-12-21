# =============================================================================
# Fichier: quizzes.py
# Projet: Rivesli - Application de révision en français
# Description: Routes API pour la gestion des QCM (génération, résultats).
# =============================================================================
from fastapi import APIRouter, BackgroundTasks, status

from ...schemas.quiz import QuizOut, QuizSubmit
from ..deps import QuizServiceDep

router = APIRouter(prefix="/api/quizzes", tags=["quizzes"])


@router.get("", response_model=list[QuizOut])
async def list_quizzes(service: QuizServiceDep, summary_id: str | None = None):
    return await service.list_quizzes(summary_id)


@router.post(
    "/from-summary/{summary_id}",
    response_model=QuizOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_quiz(
    summary_id: str, background_tasks: BackgroundTasks, service: QuizServiceDep
):
    created = await service.create_for_summary(summary_id)
    background_tasks.add_task(service.generate_quiz, created["id"])
    return created


@router.get("/{quiz_id}", response_model=QuizOut)
async def get_quiz(quiz_id: str, service: QuizServiceDep):
    return await service.get_quiz(quiz_id)


@router.post("/{quiz_id}/submit", response_model=QuizOut)
async def submit_quiz(quiz_id: str, payload: QuizSubmit, service: QuizServiceDep):
    return await service.submit(quiz_id, payload.answers)


@router.delete("/{quiz_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_quiz(quiz_id: str, service: QuizServiceDep):
    await service.delete_quiz(quiz_id)
