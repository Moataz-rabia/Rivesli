from collections.abc import Callable
from datetime import UTC, datetime, time, timedelta

from ..core.time import paris_timezone
from ..repositories.summary_repository import SummaryRepository
from ..repositories.task_repository import TaskRepository

WEEKLY_GOAL = 8


class HomeService:
    def __init__(
        self,
        summary_repo: SummaryRepository,
        task_repo: TaskRepository,
        *,
        owner_id: str,
        weekly_goal: int = WEEKLY_GOAL,
        clock: Callable[[], datetime] | None = None,
    ):
        self._owner_id = owner_id
        self._summaries = summary_repo
        self._tasks = task_repo
        self._weekly_goal = weekly_goal
        self._clock = clock or (lambda: datetime.now(UTC))

    def _local_now(self) -> datetime:
        now_utc = self._clock().astimezone(UTC).replace(tzinfo=None)
        tz = paris_timezone(now_utc.date())
        return (now_utc + tz.utcoffset(None)).replace(tzinfo=tz)

    def _bounds(self) -> tuple[datetime, datetime, datetime, datetime]:
        today = self._local_now().date()
        tomorrow = today + timedelta(days=1)
        week_day = today - timedelta(days=today.weekday())
        week_end_day = week_day + timedelta(days=7)
        day_start = datetime.combine(today, time.min, tzinfo=paris_timezone(today))
        day_end = datetime.combine(tomorrow, time.min, tzinfo=paris_timezone(tomorrow))
        week_start = datetime.combine(week_day, time.min, tzinfo=paris_timezone(week_day))
        week_end = datetime.combine(
            week_end_day, time.min, tzinfo=paris_timezone(week_end_day)
        )
        return (
            week_start.astimezone(UTC),
            week_end.astimezone(UTC),
            day_start.astimezone(UTC),
            day_end.astimezone(UTC),
        )

    async def get_home(self) -> dict:
        week_start, week_end, day_start, day_end = self._bounds()
        completed = await self._summaries.count_completed_between(
            self._owner_id, week_start, week_end
        )
        continuer = await self._summaries.last_opened(self._owner_id)
        tasks = await self._tasks.list_due_between(
            self._owner_id, day_start, day_end, done=False
        )
        return {
            "objectif": {
                "fait": min(completed, self._weekly_goal),
                "objectif": self._weekly_goal,
            },
            "continuer": continuer,
            "taches_du_jour": tasks,
        }
