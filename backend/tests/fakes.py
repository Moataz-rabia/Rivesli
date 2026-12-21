# =============================================================================
# Fichier: fakes.py
# Projet: Rivesli - Application de révision en français
# Description: Mocks et fakes pour les tests unitaires (pas d'appel réseau, pas de MongoDB réel).
# =============================================================================
from datetime import UTC, datetime
from itertools import count

from pymongo.errors import DuplicateKeyError

from app.core.exceptions import QuotaExceededError

VALID_QUIZ = {
    "titre": "QCM Réseaux",
    "questions": [
        {
            "enonce": f"Question {i + 1} ?",
            "choix": ["Réponse A", "Réponse B", "Réponse C", "Réponse D"],
            "bonne_reponse": i % 4,
            "explication": "Explication.",
        }
        for i in range(10)
    ],
}

VALID_FICHE = {
    "titre": "Réseaux - Fiche",
    "matiere": "Réseaux",
    "chapitres": ["Chapitre 1"],
    "sections": [
        {
            "titre": "Bases",
            "notions": [
                {
                    "titre": "IP",
                    "explication": "Adresse d un hote.",
                    "points": ["Identifie un hote"],
                    "astuce": None,
                }
            ],
        }
    ],
    "pieges_frequents": ["Confondre IP et MAC"],
    "checklist": ["Je sais définir une adresse IP"],
}

OWNER_ID = "user-1"
OTHER_OWNER_ID = "user-2"
LEGACY_OWNER_ID = "0" * 24


class FakeUserRepository:
    def __init__(self):
        self._data: dict[str, dict] = {}
        self._ids = count(1)

    async def ensure_indexes(self):
        return None

    async def create(self, data, user_id=None):
        uid = user_id or str(next(self._ids))
        if uid in self._data:
            raise DuplicateKeyError("user_id")
        email = data.get("email")
        if email and any(item.get("email") == email for item in self._data.values()):
            raise DuplicateKeyError("email")
        self._data[uid] = {**data, "id": uid}
        return self._data[uid]

    async def get(self, user_id):
        return self._data.get(user_id)

    async def get_by_email(self, email):
        return next(
            (item for item in self._data.values() if item.get("email") == email),
            None,
        )

    async def update(self, user_id, changes):
        user = self._data.get(user_id)
        if user is None or not changes:
            return user
        email = changes.get("email")
        if email and any(
            item.get("email") == email and item["id"] != user_id
            for item in self._data.values()
        ):
            raise DuplicateKeyError("email")
        user.update(changes)
        return user

    async def delete(self, user_id):
        return self._data.pop(user_id, None) is not None

    async def list_inactive_guests(self, cutoff):
        return [
            item
            for item in self._data.values()
            if item.get("is_guest")
            and (item.get("last_seen_at") or item.get("created_at")) is not None
            and (item.get("last_seen_at") or item.get("created_at")) < cutoff
        ]


class FakeTaskRepository:
    """In-memory stand-in for TaskRepository, same interface."""

    def __init__(self):
        self._data: dict[str, dict] = {}
        self._ids = count(1)

    async def ensure_indexes(self):
        return None

    async def list(self, owner_id, done=None):
        return [
            task
            for task in self._data.values()
            if task["owner_id"] == owner_id and (done is None or task["done"] == done)
        ]

    async def list_due_between(self, owner_id, start, end, done=False):
        items = [
            task
            for task in self._data.values()
            if task["owner_id"] == owner_id
            and task.get("done") is done
            and (due := task.get("due_at")) is not None
            and start <= due < end
        ]
        return sorted(items, key=lambda task: task["due_at"])

    async def get(self, owner_id, task_id):
        task = self._data.get(task_id)
        return task if task and task["owner_id"] == owner_id else None

    async def create(self, owner_id, data):
        task_id = str(next(self._ids))
        self._data[task_id] = {**data, "owner_id": owner_id, "id": task_id}
        return self._data[task_id]

    async def update(self, owner_id, task_id, changes):
        task = await self.get(owner_id, task_id)
        if task is None or not changes:
            return task
        task.update(changes)
        return task

    async def delete(self, owner_id, task_id):
        if await self.get(owner_id, task_id) is None:
            return False
        del self._data[task_id]
        return True

    async def delete_all_for_owner(self, owner_id):
        ids = [tid for tid, task in self._data.items() if task["owner_id"] == owner_id]
        for tid in ids:
            del self._data[tid]
        return len(ids)

    async def reassign_owner(self, from_owner_id, to_owner_id):
        count = 0
        for task in self._data.values():
            if task["owner_id"] == from_owner_id:
                task["owner_id"] = to_owner_id
                count += 1
        return count

    async def backfill_owner(self, owner_id):
        count = 0
        for task in self._data.values():
            if "owner_id" not in task:
                task["owner_id"] = owner_id
                count += 1
        return count


class FakeSummaryRepository:
    def __init__(self):
        self._data: dict[str, dict] = {}
        self._ids = count(1)

    async def ensure_indexes(self):
        return None

    async def list(self, owner_id):
        return [item for item in self._data.values() if item["owner_id"] == owner_id]

    async def count_completed_between(self, owner_id, start, end):
        count = 0
        for doc in self._data.values():
            if doc["owner_id"] != owner_id or doc.get("status") != "pret":
                continue
            reference = doc.get("completed_at") or doc.get("created_at")
            if reference is not None and start <= reference < end:
                count += 1
        return count

    async def count_created_since(self, owner_id, start, end):
        return sum(
            1
            for doc in self._data.values()
            if doc["owner_id"] == owner_id
            and doc.get("created_at") is not None
            and start <= doc["created_at"] < end
        )

    async def last_opened(self, owner_id):
        ready = [
            doc
            for doc in self._data.values()
            if doc["owner_id"] == owner_id and doc.get("status") == "pret"
        ]
        if not ready:
            return None
        floor = datetime.min.replace(tzinfo=UTC)
        return max(
            ready,
            key=lambda doc: (
                doc.get("last_opened_at") or floor,
                doc.get("created_at") or floor,
                doc["id"],
            ),
        )

    async def get(self, owner_id, summary_id):
        doc = self._data.get(summary_id)
        return doc if doc and doc["owner_id"] == owner_id else None

    async def create(self, owner_id, data):
        summary_id = str(next(self._ids))
        self._data[summary_id] = {**data, "owner_id": owner_id, "id": summary_id}
        return self._data[summary_id]

    async def update(self, owner_id, summary_id, changes):
        doc = await self.get(owner_id, summary_id)
        if doc is None or not changes:
            return doc
        doc.update(changes)
        return doc

    async def delete(self, owner_id, summary_id):
        if await self.get(owner_id, summary_id) is None:
            return None
        return self._data.pop(summary_id)

    async def fail_stale(self, cutoff, changes):
        count = 0
        for doc in self._data.values():
            created_at = doc.get("created_at")
            if doc.get("status") == "en_cours" and created_at is not None and created_at < cutoff:
                doc.update(changes)
                count += 1
        return count

    async def delete_all_for_owner(self, owner_id):
        ids = [sid for sid, doc in self._data.items() if doc["owner_id"] == owner_id]
        docs = [self._data.pop(sid) for sid in ids]
        return docs

    async def reassign_owner(self, from_owner_id, to_owner_id):
        count = 0
        for doc in self._data.values():
            if doc["owner_id"] == from_owner_id:
                doc["owner_id"] = to_owner_id
                count += 1
        return count

    async def backfill_owner(self, owner_id):
        count = 0
        for doc in self._data.values():
            if "owner_id" not in doc:
                doc["owner_id"] = owner_id
                count += 1
        return count


class FakeQuizRepository:
    def __init__(self):
        self._data: dict[str, dict] = {}
        self._ids = count(1)

    async def ensure_indexes(self):
        return None

    async def list(self, owner_id, summary_id=None):
        return [
            doc
            for doc in self._data.values()
            if doc["owner_id"] == owner_id
            and (summary_id is None or doc.get("summary_id") == summary_id)
        ]

    async def get(self, owner_id, quiz_id):
        doc = self._data.get(quiz_id)
        return doc if doc and doc["owner_id"] == owner_id else None

    async def create(self, owner_id, data):
        quiz_id = str(next(self._ids))
        self._data[quiz_id] = {**data, "owner_id": owner_id, "id": quiz_id}
        return self._data[quiz_id]

    async def update(self, owner_id, quiz_id, changes):
        doc = await self.get(owner_id, quiz_id)
        if doc is None or not changes:
            return doc
        doc.update(changes)
        return doc

    async def delete(self, owner_id, quiz_id):
        if await self.get(owner_id, quiz_id) is None:
            return None
        return self._data.pop(quiz_id)

    async def count_created_since(self, owner_id, start, end):
        return sum(
            1
            for doc in self._data.values()
            if doc["owner_id"] == owner_id
            and doc.get("created_at") is not None
            and start <= doc["created_at"] < end
        )

    async def fail_stale(self, cutoff, changes):
        count = 0
        for doc in self._data.values():
            created_at = doc.get("created_at")
            if doc.get("status") == "en_cours" and created_at is not None and created_at < cutoff:
                doc.update(changes)
                count += 1
        return count

    async def delete_all_for_owner(self, owner_id):
        ids = [qid for qid, doc in self._data.items() if doc["owner_id"] == owner_id]
        for qid in ids:
            del self._data[qid]
        return len(ids)

    async def reassign_owner(self, from_owner_id, to_owner_id):
        count = 0
        for doc in self._data.values():
            if doc["owner_id"] == from_owner_id:
                doc["owner_id"] = to_owner_id
                count += 1
        return count

    async def backfill_owner(self, owner_id):
        count = 0
        for doc in self._data.values():
            if "owner_id" not in doc:
                doc["owner_id"] = owner_id
                count += 1
        return count


class FakeQuotaService:
    def __init__(self, blocked=False):
        self.blocked = blocked
        self.calls: list[tuple[str, bool]] = []

    async def check(self, owner_id, is_guest):
        self.calls.append((owner_id, is_guest))
        if self.blocked:
            raise QuotaExceededError(1, is_guest)


class FakeAIClient:
    def __init__(self, outcomes=None, quiz_outcomes=None):
        self.outcomes = list(outcomes) if outcomes is not None else [VALID_FICHE]
        self.quiz_outcomes = list(quiz_outcomes) if quiz_outcomes is not None else [VALID_QUIZ]
        self.calls = 0
        self.quiz_calls = 0

    async def generate_summary(self, text, source_name, summary_id=None):
        self.calls += 1
        if not self.outcomes:
            return VALID_FICHE
        outcome = self.outcomes[min(self.calls - 1, len(self.outcomes) - 1)]
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    async def generate_quiz(self, fiche, summary_id=None):
        self.quiz_calls += 1
        if not self.quiz_outcomes:
            return VALID_QUIZ
        outcome = self.quiz_outcomes[min(self.quiz_calls - 1, len(self.quiz_outcomes) - 1)]
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome
