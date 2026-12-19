from collections.abc import Callable
from datetime import UTC, datetime

from ..core.config import settings
from ..core.exceptions import QuotaExceededError
from ..core.time import paris_day_bounds_utc
from ..repositories.quiz_repository import QuizRepository
from ..repositories.summary_repository import SummaryRepository


class QuotaService:
    def __init__(
        self,
        summary_repo: SummaryRepository,
        quiz_repo: QuizRepository,
        *,
        clock: Callable[[], datetime] | None = None,
    ):
        self._summaries = summary_repo
        self._quizzes = quiz_repo
        self._clock = clock or (lambda: datetime.now(UTC))

    async def check(self, user_id: str, is_guest: bool) -> None:
        start, end = paris_day_bounds_utc(self._clock())
        limit = (
            settings.guest_daily_generation_limit
            if is_guest
            else settings.account_daily_generation_limit
        )
        used = await self._summaries.count_created_since(user_id, start, end)
        used += await self._quizzes.count_created_since(user_id, start, end)
        if used >= limit:
            raise QuotaExceededError(limit, is_guest)
