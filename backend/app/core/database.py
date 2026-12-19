from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from .config import settings

client: AsyncMongoClient = AsyncMongoClient(settings.mongo_url)


def get_db() -> AsyncDatabase:
    return client[settings.mongo_db]
