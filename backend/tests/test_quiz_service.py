import pytest

from app.core.exceptions import BadRequestError, NotFoundError, QuotaExceededError
from app.services.quiz_service import QuizService
from tests.fakes import (
    OWNER_ID,
    VALID_FICHE,
    FakeAIClient,
    FakeQuizRepository,
    FakeQuotaService,
    FakeSummaryRepository,
)


async def make_ready_summary(repo):
    return await repo.create(
        OWNER_ID,
        {
            "titre": "Réseaux",
            "source_filename": "cours.pdf",
            "status": "pret",
            "error": None,
            "error_code": None,
            "fiche": VALID_FICHE,
            "created_at": None,
            "completed_at": None,
            "last_opened_at": None,
        },
    )


def make_service(summaries):
    return QuizService(
        FakeQuizRepository(),
        summaries,
        ai_client=FakeAIClient(),
        owner_id=OWNER_ID,
        quota_service=FakeQuotaService(),
    )


async def test_create_quiz_requires_ready_summary():
    summaries = FakeSummaryRepository()
    await summaries.create(OWNER_ID, {"titre": "R", "status": "en_cours", "fiche": None})
    service = make_service(summaries)
    with pytest.raises(BadRequestError):
        await service.create_for_summary("1")


async def test_quota_blocks_quiz_creation():
    summaries = FakeSummaryRepository()
    summary = await make_ready_summary(summaries)
    service = QuizService(
        FakeQuizRepository(),
        summaries,
        ai_client=FakeAIClient(),
        owner_id=OWNER_ID,
        quota_service=FakeQuotaService(blocked=True),
    )
    with pytest.raises(QuotaExceededError):
        await service.create_for_summary(summary["id"])


async def test_generate_quiz_marks_ready():
    summaries = FakeSummaryRepository()
    summary = await make_ready_summary(summaries)
    ai = FakeAIClient(
        quiz_outcomes=[
            {
                "titre": "QCM Réseaux",
                "questions": [
                    {
                        "enonce": "Q?",
                        "choix": ["A", "B", "C", "D"],
                        "bonne_reponse": 1,
                        "explication": "Parce que.",
                    }
                ]
                * 10,
            }
        ]
    )
    service = QuizService(
        FakeQuizRepository(),
        summaries,
        ai_client=ai,
        owner_id=OWNER_ID,
        quota_service=FakeQuotaService(),
    )
    created = await service.create_for_summary(summary["id"])
    await service.generate_quiz(created["id"])
    quiz = await service.get_quiz(created["id"])
    assert quiz["status"] == "pret"
    assert len(quiz["questions"]) == 10


async def test_submit_scores_and_keeps_best():
    summaries = FakeSummaryRepository()
    summary = await make_ready_summary(summaries)
    ai = FakeAIClient(
        quiz_outcomes=[
            {
                "titre": "QCM",
                "questions": [
                    {"enonce": "Q1", "choix": ["A", "B", "C", "D"], "bonne_reponse": 0, "explication": "ok"}
                ]
                * 2,
            }
        ]
    )
    service = QuizService(
        FakeQuizRepository(),
        summaries,
        ai_client=ai,
        owner_id=OWNER_ID,
        quota_service=FakeQuotaService(),
    )
    created = await service.create_for_summary(summary["id"])
    await service.generate_quiz(created["id"])

    quiz = await service.submit(created["id"], [0, 3])
    assert quiz["last_score"] == 1
    assert quiz["best_score"] == 1
    quiz = await service.submit(created["id"], [0, 0])
    assert quiz["last_score"] == 2
    assert quiz["best_score"] == 2
    quiz = await service.submit(created["id"], [1, 1])
    assert quiz["last_score"] == 0
    assert quiz["best_score"] == 2


async def test_unknown_quiz_raises():
    service = make_service(FakeSummaryRepository())
    with pytest.raises(NotFoundError):
        await service.get_quiz("missing")
