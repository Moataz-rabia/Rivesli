# =============================================================================
# Fichier: home.py
# Projet: Rivesli - Application de révision en français
# Description: Routes API pour les ressources statiques et l'accueil de l'app.
# =============================================================================
from fastapi import APIRouter

from ...schemas.home import HomeOut
from ..deps import HomeServiceDep

router = APIRouter(prefix="/api/home", tags=["home"])


@router.get("", response_model=HomeOut)
async def get_home(service: HomeServiceDep):
    return await service.get_home()
