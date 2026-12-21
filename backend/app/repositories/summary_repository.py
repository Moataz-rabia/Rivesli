# =============================================================================
# Fichier: summary_repository.py
# Projet: Rivesli - Application de révision en français
# Description: Repository pour la persistence des fiches résumé en MongoDB.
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


def _oid(value: str) -> ObjectId | None:
    try:
        return ObjectId(value)
    except InvalidId:
        return None


class SummaryRepository:
    def __init__(self, db: AsyncDatabase):
        self._col = db.summaries

    async def ensure_indexes(self) -> None:
        await self._col.create_index("owner_id")
        await self._col.create_index([("owner_id", 1), ("created_at", -1)])
        await self._col.create_index([("owner_id", 1), ("status", 1), ("created_at", 1)])

    async def list(self, owner_id: str) -> list[dict]:
        cursor = self._col.find({"owner_id": owner_id}).sort("created_at", -1)
        return [_out(doc) async for doc in cursor]

    async def get(self, owner_id: str, summary_id: str) -> dict | None:
        oid = _oid(summary_id)
        if oid is None:
            return None
        return _out(await self._col.find_one({"_id": oid, "owner_id": owner_id}))

    async def create(self, owner_id: str, data: dict) -> dict:
        doc = dict(data) | {"owner_id": owner_id}
        result = await self._col.insert_one(doc)
        return _out(doc | {"_id": result.inserted_id})

    async def update(self, owner_id: str, summary_id: str, changes: dict) -> dict | None:
        oid = _oid(summary_id)
        if oid is None:
            return None
        doc = await self._col.find_one_and_update(
            {"_id": oid, "owner_id": owner_id},
            {"$set": changes},
            return_document=ReturnDocument.AFTER,
        )
        return _out(doc)

    async def delete(self, owner_id: str, summary_id: str) -> dict | None:
        oid = _oid(summary_id)
        if oid is None:
            return None
        doc = await self._col.find_one_and_delete({"_id": oid, "owner_id": owner_id})
        return _out(doc)

    async def count_completed_between(
        self, owner_id: str, start: datetime, end: datetime
    ) -> int:
        query = {
            "owner_id": owner_id,
            "status": "pret",
            "$or": [
                {"completed_at": {"$gte": start, "$lt": end}},
                {"completed_at": None, "created_at": {"$gte": start, "$lt": end}},
            ],
        }
        return await self._col.count_documents(query)

    async def count_created_since(
        self, owner_id: str, start: datetime, end: datetime
    ) -> int:
        return await self._col.count_documents(
            {"owner_id": owner_id, "created_at": {"$gte": start, "$lt": end}}
        )

    async def last_opened(self, owner_id: str) -> dict | None:
        cursor = self._col.find({"owner_id": owner_id, "status": "pret"}).sort(
            [("last_opened_at", -1), ("created_at", -1)]
        )
        async for doc in cursor.limit(1):
            return _out(doc)
        return None

    async def fail_stale(self, cutoff: datetime, changes: dict) -> int:
        result = await self._col.update_many(
            {"status": "en_cours", "created_at": {"$lt": cutoff}},
            {"$set": changes},
        )
        return result.modified_count

    async def delete_all_for_owner(self, owner_id: str) -> list[dict]:
        docs = [doc async for doc in self._col.find({"owner_id": owner_id})]
        await self._col.delete_many({"owner_id": owner_id})
        return [_out(doc) for doc in docs]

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
