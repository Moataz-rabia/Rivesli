from datetime import UTC, datetime, timedelta

import pytest

from app.core.exceptions import (
    AccountUnavailableError,
    AuthError,
    BadRequestError,
    InvalidCredentialsError,
)
from app.services.auth_service import LEGACY_USER_ID, AuthService
from tests.fakes import (
    FakeQuizRepository,
    FakeSummaryRepository,
    FakeTaskRepository,
    FakeUserRepository,
)


@pytest.fixture
def env():
    users = FakeUserRepository()
    tasks = FakeTaskRepository()
    summaries = FakeSummaryRepository()
    quizzes = FakeQuizRepository()
    service = AuthService(users, tasks, summaries, quizzes)
    return service, users, tasks, summaries, quizzes


async def add_data(tasks, summaries, quizzes, owner_id):
    now = datetime.now(UTC)
    summary = await summaries.create(
        owner_id,
        {
            "titre": "Cours",
            "source_filename": "cours.pdf",
            "stored_name": "fiche.pdf",
            "status": "pret",
            "fiche": {"titre": "Cours"},
            "created_at": now,
        },
    )
    quiz = await quizzes.create(
        owner_id,
        {"summary_id": summary["id"], "titre": "QCM", "status": "pret", "created_at": now},
    )
    task = await tasks.create(owner_id, {"title": "Réviser", "done": False, "created_at": now})
    return summary, quiz, task


async def test_create_guest(env):
    service, users, _, _, _ = env
    user, token = await service.create_guest()
    assert user["is_guest"] is True
    assert user["email"] is None
    assert user["password_hash"] is None
    assert token
    assert await users.get(user["id"]) is not None


async def test_register_promotes_guest_and_keeps_data(env):
    service, users, tasks, summaries, quizzes = env
    guest, guest_token = await service.create_guest()
    summary, quiz, task = await add_data(tasks, summaries, quizzes, guest["id"])

    account, _ = await service.register("  Marie@Exemple.fr ", "motdepasse123", guest_token)

    assert account["id"] == guest["id"]
    assert account["is_guest"] is False
    assert account["email"] == "marie@exemple.fr"
    assert await users.get(guest["id"]) is not None
    assert (await service.get_user(guest["id"]))["email"] == "marie@exemple.fr"
    assert (await summaries.get(guest["id"], summary["id"]))["owner_id"] == guest["id"]
    assert (await quizzes.get(guest["id"], quiz["id"]))["owner_id"] == guest["id"]
    assert (await tasks.get(guest["id"], task["id"]))["owner_id"] == guest["id"]


async def test_register_without_token_creates_new_account(env):
    service, _, _, _, _ = env
    first, _ = await service.register("a@exemple.fr", "motdepasse123")
    second, _ = await service.register("b@exemple.fr", "motdepasse123")
    assert first["id"] != second["id"]


async def test_register_rejects_duplicate_email(env):
    service, _, _, _, _ = env
    await service.register("a@exemple.fr", "motdepasse123")
    with pytest.raises(AccountUnavailableError) as error:
        await service.register("A@exemple.fr", "motdepasse123")
    assert "Impossible de créer ce compte" in str(error.value)


async def test_register_rejects_short_password(env):
    service, _, _, _, _ = env
    with pytest.raises(BadRequestError) as error:
        await service.register("a@exemple.fr", "court")
    assert "8 caractères" in str(error.value)


async def test_login_errors_are_generic(env):
    service, _, _, _, _ = env
    await service.register("marie@exemple.fr", "motdepasse123")
    with pytest.raises(InvalidCredentialsError) as wrong_password:
        await service.login("marie@exemple.fr", "mauvaismot")
    with pytest.raises(InvalidCredentialsError) as unknown_email:
        await service.login("inconnu@exemple.fr", "motdepasse123")
    assert str(wrong_password.value) == str(unknown_email.value)


async def test_login_merges_guest_data_and_deletes_guest(env):
    service, users, tasks, summaries, quizzes = env
    account, _ = await service.register("marie@exemple.fr", "motdepasse123")
    guest, guest_token = await service.create_guest()
    summary, quiz, task = await add_data(tasks, summaries, quizzes, guest["id"])

    _, _, merged = await service.login("marie@exemple.fr", "motdepasse123", guest_token)

    assert merged == {"summaries": 1, "quizzes": 1, "tasks": 1}
    assert await users.get(guest["id"]) is None
    assert (await summaries.get(account["id"], summary["id"])) is not None
    assert (await quizzes.get(account["id"], quiz["id"])) is not None
    assert (await tasks.get(account["id"], task["id"])) is not None


async def test_login_without_guest_token_keeps_guest_data(env):
    service, users, tasks, summaries, quizzes = env
    await service.register("marie@exemple.fr", "motdepasse123")
    guest, _ = await service.create_guest()
    summary, _, _ = await add_data(tasks, summaries, quizzes, guest["id"])

    await service.login("marie@exemple.fr", "motdepasse123")

    assert await users.get(guest["id"]) is not None
    assert (await summaries.get(guest["id"], summary["id"])) is not None


async def test_user_from_token_rejects_deleted_user(env):
    service, _, _, _, _ = env
    from app.core.security import create_token

    with pytest.raises(AuthError):
        await service.user_from_token(create_token("user-inconnu", False))


async def test_delete_account_removes_data_and_pdfs(env, monkeypatch):
    service, users, tasks, summaries, quizzes = env
    deleted = []
    async def _record_delete(names):
        deleted.extend(names)

    monkeypatch.setattr(
        "app.services.auth_service.pdf_storage.delete_many",
        _record_delete,
    )
    user, _ = await service.register("marie@exemple.fr", "motdepasse123")
    summary, quiz, task = await add_data(tasks, summaries, quizzes, user["id"])

    await service.delete_account(user["id"])

    assert deleted == ["fiche.pdf"]
    assert await users.get(user["id"]) is None
    assert await summaries.get(user["id"], summary["id"]) is None
    assert await quizzes.get(user["id"], quiz["id"]) is None
    assert await tasks.get(user["id"], task["id"]) is None


async def test_cleanup_removes_inactive_guests(env, monkeypatch):
    service, users, tasks, summaries, quizzes = env
    async def _no_delete(_names):
        return None

    monkeypatch.setattr("app.services.auth_service.pdf_storage.delete_many", _no_delete)
    guest, _ = await service.create_guest()
    await add_data(tasks, summaries, quizzes, guest["id"])
    await users.update(guest["id"], {"last_seen_at": datetime.now(UTC) - timedelta(days=61)})

    removed = await service.cleanup_inactive_guests()

    assert removed == 1
    assert await users.get(guest["id"]) is None
    assert await tasks.list(guest["id"]) == []
    assert await summaries.list(guest["id"]) == []


async def test_cleanup_keeps_recent_guests(env):
    service, users, _, _, _ = env
    guest, _ = await service.create_guest()
    assert await service.cleanup_inactive_guests() == 0
    assert await users.get(guest["id"]) is not None


async def test_backfill_legacy_owner(env):
    service, users, tasks, summaries, quizzes = env
    tasks._data["t1"] = {"id": "t1", "title": "Ancienne tâche"}
    summaries._data["s1"] = {
        "id": "s1",
        "titre": "Ancien résumé",
        "status": "pret",
        "created_at": datetime.now(UTC),
    }
    quizzes._data["q1"] = {"id": "q1", "titre": "Ancien QCM"}

    await service.backfill_legacy_owner()

    assert await users.get(LEGACY_USER_ID) is not None
    assert tasks._data["t1"]["owner_id"] == LEGACY_USER_ID
    assert summaries._data["s1"]["owner_id"] == LEGACY_USER_ID
    assert quizzes._data["q1"]["owner_id"] == LEGACY_USER_ID


async def test_register_ignores_invalid_guest_token(env):
    service, _, _, _, _ = env
    account, _ = await service.register("marie@exemple.fr", "motdepasse123", "jeton-invalide")
    assert account["email"] == "marie@exemple.fr"


async def test_quota_error_for_guest_is_explicit():
    from app.core.exceptions import QuotaExceededError

    message = str(QuotaExceededError(3, True))
    assert "Crée un compte" in message
