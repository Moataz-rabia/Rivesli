from datetime import date, datetime

import pytest

from app.core.config import settings
from app.core.exceptions import QuotaExceededError
from app.core.time import paris_timezone
from app.services.quota_service import QuotaService
from tests.fakes import OTHER_OWNER_ID, OWNER_ID, FakeQuizRepository, FakeSummaryRepository

NOW = datetime(2026, 12, 17, 10, 0, tzinfo=paris_timezone(date(2026, 12, 17)))


@pytest.fixture
def quota(monkeypatch):
    monkeypatch.setattr(settings, "guest_daily_generation_limit", 3)
    monkeypatch.setattr(settings, "account_daily_generation_limit", 10)
    summaries = FakeSummaryRepository()
    quizzes = FakeQuizRepository()
    return QuotaService(summaries, quizzes, clock=lambda: NOW), summaries, quizzes


async def add_summary(summaries, owner_id):
    await summaries.create(
        owner_id,
        {"titre": "Résumé", "status": "en_cours", "created_at": NOW},
    )


async def add_quiz(quizzes, owner_id):
    await quizzes.create(
        owner_id,
        {"titre": "QCM", "status": "en_cours", "created_at": NOW},
    )


async def test_guest_quota_counts_summaries_and_quizzes(quota):
    service, summaries, quizzes = quota
    await add_summary(summaries, OWNER_ID)
    await add_quiz(quizzes, OWNER_ID)
    await service.check(OWNER_ID, True)

    await add_summary(summaries, OWNER_ID)
    with pytest.raises(QuotaExceededError) as error:
        await service.check(OWNER_ID, True)
    assert "Crée un compte" in str(error.value)


async def test_account_quota_is_higher(quota):
    service, summaries, quizzes = quota
    for _ in range(3):
        await add_summary(summaries, OWNER_ID)
        await add_quiz(quizzes, OWNER_ID)
    await service.check(OWNER_ID, False)

    for _ in range(2):
        await add_summary(summaries, OWNER_ID)
        await add_quiz(quizzes, OWNER_ID)
    with pytest.raises(QuotaExceededError):
        await service.check(OWNER_ID, False)


async def test_quota_is_per_owner(quota):
    service, summaries, _ = quota
    for _ in range(3):
        await add_summary(summaries, OWNER_ID)
    with pytest.raises(QuotaExceededError):
        await service.check(OWNER_ID, True)
    await service.check(OTHER_OWNER_ID, True)
