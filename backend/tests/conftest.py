from datetime import UTC, datetime

import pytest

from app.api.deps import get_current_user
from app.core.config import settings
from app.main import app
from tests.fakes import OWNER_ID


@pytest.fixture(autouse=True)
def no_startup_tasks(monkeypatch):
    async def _noop():
        return None

    monkeypatch.setattr("app.main.startup_tasks", _noop)


@pytest.fixture(autouse=True)
def fake_auth(monkeypatch):
    monkeypatch.setattr(settings, "auth_secret_key", "test-secret-key-that-is-long-enough")
    now = datetime.now(UTC)
    user = {
        "id": OWNER_ID,
        "is_guest": True,
        "email": None,
        "created_at": now,
        "last_seen_at": now,
    }
    app.dependency_overrides[get_current_user] = lambda: user
    yield user
    app.dependency_overrides.pop(get_current_user, None)
