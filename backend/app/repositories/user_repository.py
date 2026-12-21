# =============================================================================
# Fichier: user_repository.py
# Projet: Rivesli - Application de révision en français
# Description: Repository pour la persistence des utilisateurs en MongoDB.
# =============================================================================
from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase


def _out(doc: dict | None) -> dict | None:
    if doc is None:
        return None
    doc = dict(doc)
    doc["id"] = str(doc.pop("_id"))
    return doc


def _oid(user_id: str) -> ObjectId | None:
    try:
        return ObjectId(user_id)
    except InvalidId:
        return None


class UserRepository:
    """The only place that talks to MongoDB for users."""

    def __init__(self, db: AsyncDatabase):
        self._col = db.users

    async def ensure_indexes(self) -> None:
        await self._col.create_index(
            "email",
            unique=True,
            partialFilterExpression={"email": {"$type": "string"}},
        )

    async def create(self, data: dict, user_id: str | None = None) -> dict:
        doc = dict(data)
        if user_id is not None:
            doc["_id"] = _oid(user_id)
        result = await self._col.insert_one(doc)
        return _out(doc | {"_id": result.inserted_id})

    async def get(self, user_id: str) -> dict | None:
        oid = _oid(user_id)
        return _out(await self._col.find_one({"_id": oid})) if oid else None

    async def get_by_email(self, email: str) -> dict | None:
        return _out(await self._col.find_one({"email": email}))

    async def update(self, user_id: str, changes: dict) -> dict | None:
        oid = _oid(user_id)
        if oid is None or not changes:
            return None if oid is None else await self.get(user_id)
        doc = await self._col.find_one_and_update(
            {"_id": oid}, {"$set": changes}, return_document=ReturnDocument.AFTER
        )
        return _out(doc)

    async def delete(self, user_id: str) -> bool:
        oid = _oid(user_id)
        return bool(oid and (await self._col.delete_one({"_id": oid})).deleted_count)

    async def list_inactive_guests(self, cutoff: datetime) -> list[dict]:
        query = {
            "is_guest": True,
            "$or": [
                {"last_seen_at": {"$lt": cutoff}},
                {"last_seen_at": {"$exists": False}, "created_at": {"$lt": cutoff}},
            ],
        }
        return [_out(doc) async for doc in self._col.find(query)]

    async def count_documents(self) -> int:
        return await self._col.count_documents({})
