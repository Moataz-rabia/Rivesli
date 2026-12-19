import calendar
from datetime import UTC, date, datetime, time, timedelta, timezone

PARIS_STD = timezone(timedelta(hours=1), "CET")
PARIS_DST = timezone(timedelta(hours=2), "CEST")


def _last_sunday(year: int, month: int) -> date:
    last_day = date(year, month, calendar.monthrange(year, month)[1])
    return last_day - timedelta(days=(last_day.weekday() + 1) % 7)


def paris_timezone(day: date) -> timezone:
    start = _last_sunday(day.year, 3)
    end = _last_sunday(day.year, 10)
    return PARIS_DST if start < day <= end else PARIS_STD


def paris_day_bounds_utc(moment: datetime) -> tuple[datetime, datetime]:
    moment_utc = moment.astimezone(UTC)
    day = moment_utc.astimezone(paris_timezone(moment_utc.date())).date()
    start = datetime.combine(day, time.min, tzinfo=paris_timezone(day))
    end_day = day + timedelta(days=1)
    end = datetime.combine(end_day, time.min, tzinfo=paris_timezone(end_day))
    return start.astimezone(UTC), end.astimezone(UTC)
