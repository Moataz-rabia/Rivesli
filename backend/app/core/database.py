# =============================================================================
# Fichier: database.py
# Projet: Rivesli - Application de révision en français
# Description: Connexion et configuration de la base de données MongoDB async.
# =============================================================================
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from .config import settings

client: AsyncMongoClient = AsyncMongoClient(settings.mongo_url)


def get_db() -> AsyncDatabase:
    return client[settings.mongo_db]
