from datetime import UTC, date, datetime, time, timedelta

from app.services.home_service import WEEKLY_GOAL, HomeService, paris_timezone
from tests.fakes import OWNER_ID, VALID_FICHE, FakeSummaryRepository, FakeTaskRepository

NOW = datetime(2026, 12, 17, 10, 0, tzinfo=paris_timezone(date(2026, 12, 17)))


def make_service():
    return HomeService(
        FakeSummaryRepository(),
        FakeTaskRepository(),
        owner_id=OWNER_ID,
        clock=lambda: NOW,
    )


def week_start():
    day = NOW.date() - timedelta(days=NOW.weekday())
    return datetime.combine(day, time.min, tzinfo=paris_timezone(day))


async def add_summary(
    repo,
    *,
    titre="Résumé",
    status="pret",
    created_at=None,
    completed_at=None,
    last_opened_at=None,
):
    return await repo.create(
        OWNER_ID,
        {
            "titre": titre,
            "source_filename": "cours.pdf",
            "status": status,
            "error": None,
            "error_code": None,
            "fiche": VALID_FICHE,
            "created_at": created_at or NOW - timedelta(hours=1),
            "completed_at": completed_at,
            "last_opened_at": last_opened_at,
        }
    )


async def add_task(repo, *, title, due_at, done=False):
    return await repo.create(
        OWNER_ID,
        {
            "title": title,
            "due_at": due_at.astimezone(UTC) if due_at else None,
            "kind": "resume",
            "done": done,
            "created_at": NOW - timedelta(days=1),
            "completed_at": None,
        }
    )


async def test_objectif_counts_only_completed_this_week():
    service = make_service()
    start = week_start()
    for index in range(5):
        await add_summary(service._summaries, completed_at=start + timedelta(minutes=index + 1))
    await add_summary(service._summaries, completed_at=start - timedelta(microseconds=1))
    await add_summary(service._summaries, status="en_cours", completed_at=start)
    await add_summary(service._summaries, completed_at=None, created_at=start + timedelta(hours=1))

    home = await service.get_home()
    assert home["objectif"] == {"fait": 6, "objectif": WEEKLY_GOAL}


async def test_week_boundaries_are_inclusive_at_start_and_exclusive_at_end():
    service = make_service()
    start = week_start()
    await add_summary(service._summaries, completed_at=start)
    await add_summary(service._summaries, completed_at=start + timedelta(days=7))

    home = await service.get_home()
    assert home["objectif"]["fait"] == 1


async def test_objectif_is_capped_at_goal():
    service = make_service()
    for _ in range(WEEKLY_GOAL + 2):
        await add_summary(service._summaries, completed_at=NOW - timedelta(hours=1))

    home = await service.get_home()
    assert home["objectif"]["fait"] == WEEKLY_GOAL


async def test_continuer_uses_last_opened_at():
    service = make_service()
    older = await add_summary(service._summaries, titre="Ancienne", created_at=NOW - timedelta(days=2))
    newer = await add_summary(service._summaries, titre="Récente", created_at=NOW - timedelta(days=1))
    await service._summaries.update(OWNER_ID, older["id"], {"last_opened_at": NOW})

    home = await service.get_home()
    assert home["continuer"]["id"] == older["id"]
    assert home["continuer"]["id"] != newer["id"]


async def test_continuer_falls_back_to_latest_ready_summary():
    service = make_service()
    await add_summary(service._summaries, titre="En cours", status="en_cours", created_at=NOW)
    await add_summary(service._summaries, titre="Ancienne", created_at=NOW - timedelta(days=2))
    latest = await add_summary(service._summaries, titre="Récente", created_at=NOW - timedelta(days=1))

    home = await service.get_home()
    assert home["continuer"]["id"] == latest["id"]


async def test_taches_du_jour_filters_by_date_and_done():
    service = make_service()
    day_start = datetime.combine(
        NOW.date(), time.min, tzinfo=paris_timezone(NOW.date())
    )
    await add_task(service._tasks, title="À 9 h", due_at=day_start + timedelta(hours=9))
    await add_task(service._tasks, title="À 8 h", due_at=day_start + timedelta(hours=8))
    await add_task(service._tasks, title="Fait", due_at=day_start + timedelta(hours=10), done=True)
    await add_task(service._tasks, title="Demain", due_at=day_start + timedelta(days=1))
    await add_task(service._tasks, title="Sans échéance", due_at=None)

    home = await service.get_home()
    assert [task["title"] for task in home["taches_du_jour"]] == ["À 8 h", "À 9 h"]


async def test_home_empty():
    home = await make_service().get_home()
    assert home == {
        "objectif": {"fait": 0, "objectif": WEEKLY_GOAL},
        "continuer": None,
        "taches_du_jour": [],
    }


def test_bounds_follow_paris_summer_offset():
    summer = datetime(2026, 7, 1, 10, 0, tzinfo=paris_timezone(date(2026, 7, 1)))
    service = HomeService(
        FakeSummaryRepository(),
        FakeTaskRepository(),
        owner_id=OWNER_ID,
        clock=lambda: summer,
    )
    _, _, day_start, day_end = service._bounds()
    assert day_start == datetime(2026, 6, 30, 22, 0, tzinfo=UTC)
    assert day_end == datetime(2026, 7, 1, 22, 0, tzinfo=UTC)
