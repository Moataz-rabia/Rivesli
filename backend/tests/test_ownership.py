import asyncio
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_task_repository
from app.core.exceptions import NotFoundError
from app.main import app
from app.schemas.task import TaskUpdate
from app.services.home_service import HomeService
from app.services.quiz_service import QuizService
from app.services.summary_service import SummaryService
from app.services.task_service import TaskService
from tests.fakes import (
    OTHER_OWNER_ID,
    OWNER_ID,
    FakeAIClient,
    FakeQuizRepository,
    FakeSummaryRepository,
    FakeTaskRepository,
)


@pytest.fixture
def repos():
    return FakeTaskRepository(), FakeSummaryRepository(), FakeQuizRepository()


async def test_task_service_cannot_read_or_change_another_owner(repos):
    tasks, _, _ = repos
    foreign = await tasks.create(OTHER_OWNER_ID, {"title": "Étranger", "done": False})
    service = TaskService(tasks, owner_id=OWNER_ID)

    assert await service.list_tasks() == []
    with pytest.raises(NotFoundError):
        await service.update_task(foreign["id"], TaskUpdate(title="Modifié"))
    with pytest.raises(NotFoundError):
        await service.delete_task(foreign["id"])


async def test_summary_service_cannot_read_or_change_another_owner(repos):
    _, summaries, _ = repos
    foreign = await summaries.create(
        OTHER_OWNER_ID,
        {
            "titre": "Étranger",
            "source_filename": "cours.pdf",
            "status": "pret",
            "fiche": {"titre": "Étranger"},
            "created_at": datetime.now(UTC),
        },
    )
    service = SummaryService(
        summaries, ai_client=FakeAIClient(), owner_id=OWNER_ID
    )

    assert await service.list_summaries() == []
    with pytest.raises(NotFoundError):
        await service.get_summary(foreign["id"])
    with pytest.raises(NotFoundError):
        await service.mark_opened(foreign["id"])
    with pytest.raises(NotFoundError):
        await service.delete_summary(foreign["id"])


async def test_quiz_service_cannot_read_or_delete_another_owner(repos):
    _, summaries, quizzes = repos
    foreign = await quizzes.create(
        OTHER_OWNER_ID, {"titre": "Étranger", "status": "pret", "created_at": datetime.now(UTC)}
    )
    service = QuizService(
        quizzes,
        summaries,
        ai_client=FakeAIClient(),
        owner_id=OWNER_ID,
    )

    assert await service.list_quizzes() == []
    with pytest.raises(NotFoundError):
        await service.get_quiz(foreign["id"])
    with pytest.raises(NotFoundError):
        await service.delete_quiz(foreign["id"])


async def test_home_ignores_another_owner(repos):
    tasks, summaries, _ = repos
    now = datetime.now(UTC)
    await tasks.create(
        OTHER_OWNER_ID,
        {"title": "Étranger", "done": False, "due_at": now, "created_at": now},
    )
    await summaries.create(
        OTHER_OWNER_ID,
        {
            "titre": "Étranger",
            "source_filename": "cours.pdf",
            "status": "pret",
            "created_at": now,
            "completed_at": now,
        },
    )
    service = HomeService(summaries, tasks, owner_id=OWNER_ID)

    home = await service.get_home()
    assert home == {
        "objectif": {"fait": 0, "objectif": 8},
        "continuer": None,
        "taches_du_jour": [],
    }


def test_api_cannot_change_another_owner_task(repos):
    tasks, _, _ = repos
    foreign = asyncio.run(
        tasks.create(OTHER_OWNER_ID, {"title": "Étranger", "done": False})
    )
    app.dependency_overrides[get_task_repository] = lambda: tasks
    try:
        with TestClient(app) as client:
            assert client.get("/api/tasks").json() == []
            assert client.patch(f"/api/tasks/{foreign['id']}", json={"done": True}).status_code == 404
            assert client.delete(f"/api/tasks/{foreign['id']}").status_code == 404
    finally:
        app.dependency_overrides.pop(get_task_repository, None)
