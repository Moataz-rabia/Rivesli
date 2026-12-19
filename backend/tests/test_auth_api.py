import asyncio
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_auth_service, get_current_user
from app.main import app
from app.services.auth_service import AuthService
from tests.fakes import (
    FakeQuizRepository,
    FakeSummaryRepository,
    FakeTaskRepository,
    FakeUserRepository,
)


@pytest.fixture
def env(monkeypatch):
    users = FakeUserRepository()
    tasks = FakeTaskRepository()
    summaries = FakeSummaryRepository()
    quizzes = FakeQuizRepository()
    service = AuthService(users, tasks, summaries, quizzes)
    async def _no_delete(_names):
        return None

    monkeypatch.setattr("app.services.auth_service.pdf_storage.delete_many", _no_delete)
    app.dependency_overrides[get_auth_service] = lambda: service
    app.dependency_overrides.pop(get_current_user, None)
    try:
        with TestClient(app) as client:
            yield client, service, users, tasks, summaries, quizzes
    finally:
        app.dependency_overrides.pop(get_auth_service, None)


def test_guest_register_me_and_delete(env):
    client, _, users, _, _, _ = env
    guest = client.post("/api/auth/guest")
    assert guest.status_code == 201
    guest_token = guest.json()["token"]

    registered = client.post(
        "/api/auth/register",
        json={
            "email": "Marie@Exemple.fr",
            "password": "motdepasse123",
            "guest_token": guest_token,
        },
    )
    assert registered.status_code == 201
    body = registered.json()
    assert body["user"]["email"] == "marie@exemple.fr"
    assert body["user"]["is_guest"] is False
    assert "password_hash" not in body["user"]
    assert body["token"]
    assert asyncio.run(users.get(body["user"]["id"]))["id"] == guest.json()["user"]["id"]

    headers = {"Authorization": f"Bearer {body['token']}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "marie@exemple.fr"

    assert client.delete("/api/auth/me", headers=headers).status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_login_returns_merge_report(env):
    client, service, users, tasks, summaries, quizzes = env
    account, _ = asyncio.run(service.register("marie@exemple.fr", "motdepasse123"))
    guest = client.post("/api/auth/guest").json()
    now = datetime.now(UTC)
    asyncio.run(
        summaries.create(guest["user"]["id"], {"titre": "R", "created_at": now})
    )
    asyncio.run(
        quizzes.create(guest["user"]["id"], {"titre": "Q", "created_at": now})
    )
    asyncio.run(
        tasks.create(guest["user"]["id"], {"title": "T", "done": False, "created_at": now})
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "marie@exemple.fr",
            "password": "motdepasse123",
            "guest_token": guest["token"],
        },
    )

    assert response.status_code == 200
    assert response.json()["merged"] == {"summaries": 1, "quizzes": 1, "tasks": 1}
    assert asyncio.run(users.get(guest["user"]["id"])) is None
    assert account["id"] != guest["user"]["id"]


def test_login_errors_are_generic(env):
    client, service, _, _, _, _ = env
    asyncio.run(service.register("marie@exemple.fr", "motdepasse123"))

    wrong = client.post(
        "/api/auth/login", json={"email": "marie@exemple.fr", "password": "mauvais"}
    )
    unknown = client.post(
        "/api/auth/login", json={"email": "inconnu@exemple.fr", "password": "mauvais"}
    )

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"]


def test_register_validation(env):
    client, _, _, _, _, _ = env
    short = client.post(
        "/api/auth/register", json={"email": "marie@exemple.fr", "password": "court"}
    )
    invalid_email = client.post(
        "/api/auth/register", json={"email": "pas-un-email", "password": "motdepasse123"}
    )
    assert short.status_code == 422
    assert invalid_email.status_code == 400


def test_data_routes_require_valid_token(env):
    client, _, _, _, _, _ = env
    assert client.get("/api/tasks").status_code == 401
    response = client.get("/api/tasks", headers={"Authorization": "Bearer invalide"})
    assert response.status_code == 401
