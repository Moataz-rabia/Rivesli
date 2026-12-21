from typing import Annotated

# =============================================================================
# Fichier: deps.py
# Projet: Rivesli - Application de révision en français
# Description: Dépendances injectées par FastAPI (sessions DB, services, utilisateurs).
# =============================================================================
from fastapi import Depends, Request
from fastapi.security import HTTPBearer
from pymongo.asynchronous.database import AsyncDatabase

from ..core.database import get_db
from ..core.exceptions import AuthError
from ..repositories.quiz_repository import QuizRepository
from ..repositories.summary_repository import SummaryRepository
from ..repositories.task_repository import TaskRepository
from ..repositories.user_repository import UserRepository
from ..services.auth_service import AuthService
from ..services.home_service import HomeService
from ..services.quiz_service import QuizService
from ..services.quota_service import QuotaService
from ..services.summary_service import SummaryService
from ..services.task_service import TaskService

bearer_scheme = HTTPBearer(auto_error=False)


async def get_optional_token(request: Request) -> str | None:
    credentials = await bearer_scheme(request)
    return credentials.credentials if credentials else None


async def get_required_token(request: Request) -> str:
    credentials = await bearer_scheme(request)
    if credentials is None:
        raise AuthError()
    return credentials.credentials


def get_user_repository(db: Annotated[AsyncDatabase, Depends(get_db)]) -> UserRepository:
    return UserRepository(db)


def get_auth_service(
    db: Annotated[AsyncDatabase, Depends(get_db)],
) -> AuthService:
    return AuthService(
        UserRepository(db),
        TaskRepository(db),
        SummaryRepository(db),
        QuizRepository(db),
    )


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


async def get_current_user(
    token: Annotated[str, Depends(get_required_token)],
    service: AuthServiceDep,
) -> dict:
    user = await service.user_from_token(token)
    return await service.touch(user["id"]) or user


CurrentUserDep = Annotated[dict, Depends(get_current_user)]


def get_task_repository(db: Annotated[AsyncDatabase, Depends(get_db)]) -> TaskRepository:
    return TaskRepository(db)


def get_task_service(
    repo: Annotated[TaskRepository, Depends(get_task_repository)],
    user: CurrentUserDep,
) -> TaskService:
    return TaskService(repo, owner_id=user["id"])


TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


def get_summary_repository(db: Annotated[AsyncDatabase, Depends(get_db)]) -> SummaryRepository:
    return SummaryRepository(db)


def get_quiz_repository(db: Annotated[AsyncDatabase, Depends(get_db)]) -> QuizRepository:
    return QuizRepository(db)


def get_quota_service(
    summary_repo: Annotated[SummaryRepository, Depends(get_summary_repository)],
    quiz_repo: Annotated[QuizRepository, Depends(get_quiz_repository)],
) -> QuotaService:
    return QuotaService(summary_repo, quiz_repo)


QuotaServiceDep = Annotated[QuotaService, Depends(get_quota_service)]


def get_summary_service(
    repo: Annotated[SummaryRepository, Depends(get_summary_repository)],
    quota: QuotaServiceDep,
    user: CurrentUserDep,
) -> SummaryService:
    return SummaryService(
        repo,
        owner_id=user["id"],
        is_guest=bool(user.get("is_guest")),
        quota_service=quota,
    )


SummaryServiceDep = Annotated[SummaryService, Depends(get_summary_service)]


def get_home_service(
    summary_repo: Annotated[SummaryRepository, Depends(get_summary_repository)],
    task_repo: Annotated[TaskRepository, Depends(get_task_repository)],
    user: CurrentUserDep,
) -> HomeService:
    return HomeService(summary_repo, task_repo, owner_id=user["id"])


HomeServiceDep = Annotated[HomeService, Depends(get_home_service)]


def get_quiz_service(
    repo: Annotated[QuizRepository, Depends(get_quiz_repository)],
    summary_repo: Annotated[SummaryRepository, Depends(get_summary_repository)],
    quota: QuotaServiceDep,
    user: CurrentUserDep,
) -> QuizService:
    return QuizService(
        repo,
        summary_repo,
        owner_id=user["id"],
        is_guest=bool(user.get("is_guest")),
        quota_service=quota,
    )


QuizServiceDep = Annotated[QuizService, Depends(get_quiz_service)]
