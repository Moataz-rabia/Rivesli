# =============================================================================
# Fichier: task_repository.py
# Projet: Rivesli - Application de révision en français
# Description: Repository pour la persistence des tâches en MongoDB.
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


def _oid(task_id: str) -> ObjectId | None:
    try:
        return ObjectId(task_id)
    except InvalidId:
        return None


class TaskRepository:
    """The only place that talks to MongoDB for tasks. No business rules here."""

    def __init__(self, db: AsyncDatabase):
        self._col = db.tasks

    async def ensure_indexes(self) -> None:
        await self._col.create_index("owner_id")
        await self._col.create_index([("owner_id", 1), ("due_at", 1)])

    async def list(self, owner_id: str, done: bool | None = None) -> list[dict]:
        query: dict = {"owner_id": owner_id}
        if done is not None:
            query["done"] = done
        return [_out(d) async for d in self._col.find(query).sort("due_at", 1)]

    async def list_due_between(
        self, owner_id: str, start: datetime, end: datetime, done: bool = False
    ) -> list[dict]:
        query = {
            "owner_id": owner_id,
            "done": done,
            "due_at": {"$gte": start, "$lt": end},
        }
        return [_out(d) async for d in self._col.find(query).sort("due_at", 1)]

    async def get(self, owner_id: str, task_id: str) -> dict | None:
        oid = _oid(task_id)
        if oid is None:
            return None
        return _out(await self._col.find_one({"_id": oid, "owner_id": owner_id}))

    async def create(self, owner_id: str, data: dict) -> dict:
        doc = dict(data) | {"owner_id": owner_id}
        result = await self._col.insert_one(doc)
        return _out(doc | {"_id": result.inserted_id})

    async def update(self, owner_id: str, task_id: str, changes: dict) -> dict | None:
        oid = _oid(task_id)
        if oid is None:
            return None
        if not changes:
            return await self.get(owner_id, task_id)
        doc = await self._col.find_one_and_update(
            {"_id": oid, "owner_id": owner_id},
            {"$set": changes},
            return_document=ReturnDocument.AFTER,
        )
        return _out(doc)

    async def delete(self, owner_id: str, task_id: str) -> bool:
        oid = _oid(task_id)
        if oid is None:
            return False
        result = await self._col.delete_one({"_id": oid, "owner_id": owner_id})
        return result.deleted_count > 0

    async def delete_all_for_owner(self, owner_id: str) -> int:
        result = await self._col.delete_many({"owner_id": owner_id})
        return result.deleted_count

    async def reassign_owner(self, from_owner_id: str, to_owner_id: str) -> int:
        result = await self._col.update_many(
            {"owner_id": from_owner_id}, {"$set": {"owner_id": to_owner_id}}
        )
        return result.modified_count

    async def backfill_owner(self, owner_id: str) -> int:
        result = await self._col.update_many(
            {"owner_id": {"$exists": False}}, {"$set": {"owner_id": owner_id}}
        )
        return result.modified_count
