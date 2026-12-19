import pytest

from app.core.exceptions import NotFoundError
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.task_service import TaskService
from tests.fakes import OWNER_ID, FakeTaskRepository


@pytest.fixture
def service():
    return TaskService(FakeTaskRepository(), owner_id=OWNER_ID)


async def test_completed_at_follows_done(service):
    task = await service.create_task(TaskCreate(title="Lire le chapitre 5"))
    assert task["done"] is False and task["completed_at"] is None

    done = await service.update_task(task["id"], TaskUpdate(done=True))
    assert done["completed_at"] is not None

    undone = await service.update_task(task["id"], TaskUpdate(done=False))
    assert undone["completed_at"] is None


async def test_filter_by_state(service):
    a = await service.create_task(TaskCreate(title="a"))
    await service.create_task(TaskCreate(title="b"))
    await service.update_task(a["id"], TaskUpdate(done=True))
    assert len(await service.list_tasks("done")) == 1
    assert len(await service.list_tasks("todo")) == 1
    assert len(await service.list_tasks("all")) == 2


async def test_unknown_task_raises(service):
    with pytest.raises(NotFoundError):
        await service.delete_task("nope")
