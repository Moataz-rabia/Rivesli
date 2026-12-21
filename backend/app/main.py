# =============================================================================
# Fichier: main.py
# Projet: Rivesli - Application de révision en français
# Description: Point d'entrée de l'application FastAPI avec configuration des routes,
#              dépendances et démarrage du serveur.
# =============================================================================
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.routers import auth, home, quizzes, summaries, tasks
from .core.config import settings
from .core.database import client, get_db
from .core.exceptions import DomainError
from .repositories.quiz_repository import QuizRepository
from .repositories.summary_repository import SummaryRepository
from .repositories.task_repository import TaskRepository
from .repositories.user_repository import UserRepository
from .services.auth_service import AuthService
from .services.summary_service import SummaryService

logger = logging.getLogger(__name__)


async def recover_stale_summaries() -> None:
    db = get_db()
    repo = SummaryRepository(db)
    try:
        count = await SummaryService(repo).recover_stale_summaries()
    except Exception:
        logger.exception("reprise des resumes interrompus impossible")
        return
    if count:
        logger.warning("resumes interrompus mis en echec", extra={"nombre": count})


async def startup_tasks() -> None:
    db = get_db()
    service = AuthService(
        UserRepository(db),
        TaskRepository(db),
        SummaryRepository(db),
        QuizRepository(db),
    )
    try:
        await service.ensure_indexes()
        await service.backfill_legacy_owner()
        removed = await service.cleanup_inactive_guests()
    except Exception:
        logger.exception("initialisation des comptes impossible")
    else:
        if removed:
            logger.warning("invites inactifs supprimes", extra={"nombre": removed})
    await recover_stale_summaries()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await startup_tasks()
    yield
    await client.close()


app = FastAPI(title="Rivesli API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError):
    payload = {"detail": str(exc)}
    if exc.code:
        payload["code"] = exc.code
    return JSONResponse(payload, status_code=exc.status_code)


app.include_router(auth.router)
app.include_router(tasks.router)
app.include_router(summaries.router)
app.include_router(home.router)
app.include_router(quizzes.router)


@app.get("/api/health", tags=["meta"])
async def health():
    return {"status": "ok"}
