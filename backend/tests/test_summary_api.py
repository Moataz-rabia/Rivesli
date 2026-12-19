import asyncio

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_summary_repository, get_summary_service, get_task_repository
from app.core.exceptions import AiUnavailableError
from app.main import app
from app.services.summary_service import SummaryService
from tests.fakes import (
    OWNER_ID,
    VALID_FICHE,
    FakeAIClient,
    FakeQuotaService,
    FakeSummaryRepository,
    FakeTaskRepository,
)


@pytest.fixture
def env(tmp_path, monkeypatch):
    task_repo = FakeTaskRepository()
    summary_repo = FakeSummaryRepository()
    ai = FakeAIClient([VALID_FICHE])
    service = SummaryService(
        summary_repo,
        ai_client=ai,
        owner_id=OWNER_ID,
        quota_service=FakeQuotaService(),
    )
    scheduled = []
    real_generate = service.generate_summary

    async def record_generation(summary_id):
        scheduled.append(summary_id)

    service.generate_summary = record_generation
    monkeypatch.setattr("app.clients.pdf_storage.UPLOAD_DIR", tmp_path)
    monkeypatch.setattr("app.services.summary_service.extract_text", lambda data: "Texte")
    app.dependency_overrides[get_task_repository] = lambda: task_repo
    app.dependency_overrides[get_summary_repository] = lambda: summary_repo
    app.dependency_overrides[get_summary_service] = lambda: service
    with TestClient(app) as client:
        yield client, service, scheduled, real_generate
    app.dependency_overrides.clear()


def upload(client):
    return client.post(
        "/api/summaries",
        files={"file": ("cours.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )


def test_upload_returns_en_cours_and_schedules_generation(env):
    client, _, scheduled, _ = env
    res = upload(client)
    assert res.status_code == 202
    body = res.json()
    assert body["status"] == "en_cours"
    assert body["fiche"] is None
    assert scheduled == [body["id"]]
    assert client.get(f"/api/summaries/{body['id']}").json()["status"] == "en_cours"


def test_get_reflects_ready_summary(env):
    client, _, _, real_generate = env
    created = upload(client).json()
    asyncio.run(real_generate(created["id"]))
    got = client.get(f"/api/summaries/{created['id']}")
    assert got.status_code == 200
    assert got.json()["status"] == "pret"
    assert got.json()["fiche"]["titre"] == VALID_FICHE["titre"]


def test_get_reflects_failed_summary(env):
    client, service, _, real_generate = env
    service._ai = FakeAIClient([AiUnavailableError()])
    created = upload(client).json()
    asyncio.run(real_generate(created["id"]))
    got = client.get(f"/api/summaries/{created['id']}").json()
    assert got["status"] == "echec"
    assert got["error_code"] == "service_ia_indisponible"
    assert "momentanément indisponible" in got["error"]


def test_export_pdf(env):
    client, _, _, real_generate = env
    created = upload(client).json()
    asyncio.run(real_generate(created["id"]))
    res = client.get(f"/api/summaries/{created['id']}/export.pdf")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert res.content.startswith(b"%PDF")


def test_reject_non_pdf_api(env):
    client, _, _, _ = env
    res = client.post("/api/summaries", files={"file": ("cours.txt", b"hello", "text/plain")})
    assert res.status_code == 400


def test_delete_summary(env):
    client, _, _, _ = env
    created = upload(client).json()
    res = client.delete(f"/api/summaries/{created['id']}")
    assert res.status_code == 204
    assert client.get(f"/api/summaries/{created['id']}").status_code == 404


def test_open_summary(env):
    client, _, _, _ = env
    created = upload(client).json()
    res = client.post(f"/api/summaries/{created['id']}/open")
    assert res.status_code == 204
    assert client.get(f"/api/summaries/{created['id']}").json()["last_opened_at"] is not None
