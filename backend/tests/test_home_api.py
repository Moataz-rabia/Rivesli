import asyncio
from datetime import date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_home_service
from app.main import app
from app.services.home_service import HomeService, paris_timezone
from tests.fakes import OWNER_ID, VALID_FICHE, FakeSummaryRepository, FakeTaskRepository

NOW = datetime(2026, 12, 17, 10, 0, tzinfo=paris_timezone(date(2026, 12, 17)))


@pytest.fixture
def env():
    summaries = FakeSummaryRepository()
    tasks = FakeTaskRepository()
    service = HomeService(summaries, tasks, owner_id=OWNER_ID, clock=lambda: NOW)
    app.dependency_overrides[get_home_service] = lambda: service
    with TestClient(app) as client:
        yield client, summaries, tasks
    app.dependency_overrides.clear()


def test_home_api_empty(env):
    client, _, _ = env
    res = client.get("/api/home")
    assert res.status_code == 200
    assert res.json() == {
        "objectif": {"fait": 0, "objectif": 8},
        "continuer": None,
        "taches_du_jour": [],
    }


def test_home_api_with_data(env):
    client, summaries, tasks = env
    asyncio.run(
        summaries.create(
            OWNER_ID,
            {
                "titre": "Réseau",
                "source_filename": "cours.pdf",
                "status": "pret",
                "error": None,
                "error_code": None,
                "fiche": VALID_FICHE,
                "created_at": NOW - timedelta(hours=2),
                "completed_at": NOW - timedelta(hours=1),
                "last_opened_at": None,
            }
        )
    )
    asyncio.run(
        tasks.create(
            OWNER_ID,
            {
                "title": "Réviser IP",
                "due_at": NOW + timedelta(hours=2),
                "kind": "resume",
                "done": False,
                "created_at": NOW - timedelta(days=1),
                "completed_at": None,
            }
        )
    )

    body = client.get("/api/home").json()
    assert body["objectif"] == {"fait": 1, "objectif": 8}
    assert body["continuer"]["titre"] == "Réseau"
    assert [task["title"] for task in body["taches_du_jour"]] == ["Réviser IP"]
