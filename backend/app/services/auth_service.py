import re
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from pymongo.errors import DuplicateKeyError

from ..clients import pdf_storage
from ..core.config import settings
from ..core.exceptions import (
    AccountUnavailableError,
    AuthError,
    BadRequestError,
    InvalidCredentialsError,
)
from ..core.security import create_token, decode_token, hash_password, verify_password
from ..repositories.quiz_repository import QuizRepository
from ..repositories.summary_repository import SummaryRepository
from ..repositories.task_repository import TaskRepository
from ..repositories.user_repository import UserRepository

LEGACY_USER_ID = "0" * 24
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        tasks: TaskRepository,
        summaries: SummaryRepository,
        quizzes: QuizRepository,
        *,
        clock: Callable[[], datetime] | None = None,
    ):
        self._users = users
        self._tasks = tasks
        self._summaries = summaries
        self._quizzes = quizzes
        self._clock = clock or (lambda: datetime.now(UTC))

    async def ensure_indexes(self) -> None:
        await self._users.ensure_indexes()
        await self._tasks.ensure_indexes()
        await self._summaries.ensure_indexes()
        await self._quizzes.ensure_indexes()

    async def backfill_legacy_owner(self) -> None:
        if await self._users.get(LEGACY_USER_ID) is None:
            now = self._clock()
            await self._users.create(
                {
                    "is_guest": True,
                    "email": None,
                    "password_hash": None,
                    "created_at": now,
                    "last_seen_at": now,
                },
                user_id=LEGACY_USER_ID,
            )
        await self._tasks.backfill_owner(LEGACY_USER_ID)
        await self._summaries.backfill_owner(LEGACY_USER_ID)
        await self._quizzes.backfill_owner(LEGACY_USER_ID)

    async def create_guest(self) -> tuple[dict, str]:
        now = self._clock()
        user = await self._users.create(
            {
                "is_guest": True,
                "email": None,
                "password_hash": None,
                "created_at": now,
                "last_seen_at": now,
            }
        )
        return user, create_token(user["id"], True)

    async def register(
        self, email: str, password: str, guest_token: str | None = None
    ) -> tuple[dict, str]:
        normalized = self._normalize_email(email)
        self._validate_password(password)
        if await self._users.get_by_email(normalized):
            raise AccountUnavailableError()

        guest = await self._guest_from_token(guest_token)
        now = self._clock()
        data = {
            "is_guest": False,
            "email": normalized,
            "password_hash": hash_password(password),
            "created_at": now,
            "last_seen_at": now,
        }
        try:
            if guest:
                user = await self._users.update(guest["id"], data)
            else:
                user = await self._users.create(data)
        except DuplicateKeyError as exc:
            raise AccountUnavailableError() from exc
        if user is None:
            raise AccountUnavailableError()
        return user, create_token(user["id"], False)

    async def login(
        self, email: str, password: str, guest_token: str | None = None
    ) -> tuple[dict, str, dict]:
        normalized = self._normalize_email(email)
        user = await self._users.get_by_email(normalized)
        if user is None or not verify_password(password, user.get("password_hash")):
            raise InvalidCredentialsError()

        merged = {"summaries": 0, "quizzes": 0, "tasks": 0}
        guest = await self._guest_from_token(guest_token)
        if guest and guest["id"] != user["id"]:
            merged = await self._reassign(guest["id"], user["id"])
            await self._users.delete(guest["id"])

        updated = await self.touch(user["id"])
        return updated or user, create_token(user["id"], False), merged

    async def get_user(self, user_id: str) -> dict:
        user = await self._users.get(user_id)
        if user is None:
            raise AuthError()
        return user

    async def user_from_token(self, token: str) -> dict:
        user_id, _ = decode_token(token)
        return await self.get_user(user_id)

    async def touch(self, user_id: str) -> dict | None:
        return await self._users.update(user_id, {"last_seen_at": self._clock()})

    async def delete_account(self, user_id: str) -> None:
        summaries = await self._summaries.delete_all_for_owner(user_id)
        names = [item["stored_name"] for item in summaries if item.get("stored_name")]
        await pdf_storage.delete_many(names)
        await self._tasks.delete_all_for_owner(user_id)
        await self._quizzes.delete_all_for_owner(user_id)
        await self._users.delete(user_id)

    async def cleanup_inactive_guests(self) -> int:
        cutoff = self._clock() - timedelta(days=settings.guest_inactivity_days)
        guests = await self._users.list_inactive_guests(cutoff)
        for guest in guests:
            await self.delete_account(guest["id"])
        return len(guests)

    async def _reassign(self, from_owner_id: str, to_owner_id: str) -> dict:
        return {
            "summaries": await self._summaries.reassign_owner(from_owner_id, to_owner_id),
            "quizzes": await self._quizzes.reassign_owner(from_owner_id, to_owner_id),
            "tasks": await self._tasks.reassign_owner(from_owner_id, to_owner_id),
        }

    async def _guest_from_token(self, token: str | None) -> dict | None:
        if not token:
            return None
        try:
            user_id, _ = decode_token(token)
        except AuthError:
            return None
        user = await self._users.get(user_id)
        return user if user and user.get("is_guest") else None

    def _normalize_email(self, email: str) -> str:
        normalized = email.strip().lower()
        if not EMAIL_PATTERN.fullmatch(normalized):
            raise BadRequestError("Adresse email invalide.")
        return normalized

    def _validate_password(self, password: str) -> None:
        if len(password) < settings.password_min_length:
            raise BadRequestError(
                f"Le mot de passe doit contenir au moins {settings.password_min_length} caractères."
            )
