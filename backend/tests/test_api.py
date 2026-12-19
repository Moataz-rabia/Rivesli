import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_task_repository
from app.main import app
from tests.fakes import FakeTaskRepository


@pytest.fixture
def client():
    repo = FakeTaskRepository()
    app.dependency_overrides[get_task_repository] = lambda: repo
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_task_crud(client):
    created = client.post("/api/tasks", json={"title": "QCM du chapitre 7", "kind": "qcm"})
    assert created.status_code == 201
    tid = created.json()["id"]

    assert client.patch(f"/api/tasks/{tid}", json={"done": True}).json()["done"] is True
    assert len(client.get("/api/tasks?state=done").json()) == 1
    assert client.delete(f"/api/tasks/{tid}").status_code == 204


def test_not_found_and_validation(client):
    assert client.patch("/api/tasks/zzz", json={"done": True}).status_code == 404
    assert client.post("/api/tasks", json={"title": ""}).status_code == 422
