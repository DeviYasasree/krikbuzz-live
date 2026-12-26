import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.db.base import DatabaseStore, DuplicateRecordError


def _strip_mongo_id(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if doc is None:
        return None
    clean = dict(doc)
    clean.pop("_id", None)
    return clean


class MongoStore(DatabaseStore):
    """Production MongoDB Atlas repository using Motor async driver."""

    mode = "mongo"

    def __init__(self, uri: str, db_name: str) -> None:
        self._uri = uri
        self._db_name = db_name
        self._client: Optional[AsyncIOMotorClient] = None
        self._db: Optional[AsyncIOMotorDatabase] = None

    @property
    def db(self) -> AsyncIOMotorDatabase:
        if self._db is None:
            raise RuntimeError("MongoStore is not connected.")
        return self._db

    async def connect(self) -> None:
        self._client = AsyncIOMotorClient(
            self._uri,
            serverSelectionTimeoutMS=5000,
            uuidRepresentation="standard",
        )
        await self._client.admin.command("ping")
        self._db = self._client[self._db_name]
        await self._ensure_indexes()

    async def _ensure_indexes(self) -> None:
        # Users
        await self.db.users.create_index([("email", ASCENDING)], unique=True)
        await self.db.users.create_index([("id", ASCENDING)], unique=True)

        # Matches
        await self.db.matches.create_index([("match_id", ASCENDING)], unique=True)

        # Deliveries (unique sequence per match!)
        await self.db.deliveries.create_index(
            [("match_id", ASCENDING), ("seq", ASCENDING)], unique=True
        )
        await self.db.deliveries.create_index(
            [("match_id", ASCENDING), ("cycle", ASCENDING), ("innings", ASCENDING), ("over", ASCENDING)]
        )

        # Predictions (one per fan per match/cycle/innings/over!)
        await self.db.predictions.create_index(
            [
                ("match_id", ASCENDING),
                ("user_id", ASCENDING),
                ("cycle", ASCENDING),
                ("innings", ASCENDING),
                ("over", ASCENDING),
            ],
            unique=True,
        )
        await self.db.predictions.create_index(
            [("match_id", ASCENDING), ("cycle", ASCENDING), ("innings", ASCENDING), ("over", ASCENDING), ("status", ASCENDING)]
        )
        await self.db.predictions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])

        # Chat messages
        await self.db.chat_messages.create_index(
            [("match_id", ASCENDING), ("created_at", DESCENDING)]
        )

        # Cricket IQ
        await self.db.iq_questions.create_index(
            [("match_id", ASCENDING), ("cycle", ASCENDING), ("innings", ASCENDING), ("over", ASCENDING)],
            unique=True,
        )
        await self.db.iq_answers.create_index(
            [
                ("match_id", ASCENDING),
                ("user_id", ASCENDING),
                ("cycle", ASCENDING),
                ("innings", ASCENDING),
                ("over", ASCENDING),
            ],
            unique=True,
        )

        # Innings recaps
        await self.db.innings_recaps.create_index(
            [("match_id", ASCENDING), ("cycle", ASCENDING), ("innings", ASCENDING)],
            unique=True,
        )

    async def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
            self._db = None

    # ---- Users ----
    async def create_user(self, user: Dict[str, Any]) -> Dict[str, Any]:
        doc = dict(user)
        doc["email"] = doc["email"].lower()
        try:
            await self.db.users.insert_one(doc)
        except DuplicateKeyError:
            raise DuplicateRecordError("Email already registered.")
        return _strip_mongo_id(doc) or {}

    async def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        doc = await self.db.users.find_one({"email": email.lower()})
        return _strip_mongo_id(doc)

    async def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        doc = await self.db.users.find_one({"id": user_id})
        return _strip_mongo_id(doc)

    async def upsert_admin_user(self, email: str, password_hash: str, name: str) -> Dict[str, Any]:
        key = email.lower()
        now = datetime.now(timezone.utc).isoformat()
        doc = await self.db.users.find_one_and_update(
            {"email": key},
            {
                "$set": {
                    "email": key,
                    "name": name,
                    "role": "admin",
                    "password_hash": password_hash,
                },
                "$setOnInsert": {
                    "id": str(uuid.uuid4()),
                    "created_at": now,
                },
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return _strip_mongo_id(doc) or {}

    # ---- Matches ----
    async def upsert_match(self, match: Dict[str, Any]) -> Dict[str, Any]:
        doc = dict(match)
        await self.db.matches.replace_one(
            {"match_id": doc["match_id"]}, doc, upsert=True
        )
        return doc

    async def get_match(self, match_id: str) -> Optional[Dict[str, Any]]:
        doc = await self.db.matches.find_one({"match_id": match_id})
        return _strip_mongo_id(doc)

    async def list_matches(self) -> List[Dict[str, Any]]:
        cursor = self.db.matches.find({})
        return [_strip_mongo_id(d) for d in await cursor.to_list(length=100) if d]

    # ---- Counters & Deliveries ----
    async def next_delivery_seq(self, match_id: str) -> int:
        doc = await self.db.counters.find_one_and_update(
            {"_id": f"delivery_seq:{match_id}"},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return int(doc["seq"])

    async def insert_delivery(self, delivery: Dict[str, Any]) -> Dict[str, Any]:
        doc = dict(delivery)
        try:
            await self.db.deliveries.insert_one(doc)
        except DuplicateKeyError:
            raise DuplicateRecordError(
                f"Duplicate delivery seq {doc['seq']} for match {doc['match_id']}."
            )
        return _strip_mongo_id(doc) or {}

    async def get_deliveries_since(
        self, match_id: str, since_seq: int = 0, limit: int = 500
    ) -> List[Dict[str, Any]]:
        cursor = (
            self.db.deliveries.find(
                {"match_id": match_id, "seq": {"$gt": int(since_seq)}}
            )
            .sort("seq", ASCENDING)
            .limit(limit)
        )
        return [_strip_mongo_id(d) for d in await cursor.to_list(length=limit) if d]

    async def get_deliveries_for_cycle(
        self, match_id: str, cycle: int, innings: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        query: Dict[str, Any] = {"match_id": match_id, "cycle": int(cycle)}
        if innings is not None:
            query["innings"] = int(innings)
        cursor = self.db.deliveries.find(query).sort("seq", ASCENDING)
        return [_strip_mongo_id(d) for d in await cursor.to_list(length=1000) if d]

    async def get_latest_delivery(self, match_id: str) -> Optional[Dict[str, Any]]:
        doc = await self.db.deliveries.find_one(
            {"match_id": match_id}, sort=[("seq", DESCENDING)]
        )
        return _strip_mongo_id(doc)

    async def update_delivery_commentary(
        self, match_id: str, seq: int, commentary: str, commentary_source: str
    ) -> bool:
        result = await self.db.deliveries.update_one(
            {"match_id": match_id, "seq": int(seq)},
            {
                "$set": {
                    "commentary": commentary,
                    "commentary_source": commentary_source,
                }
            },
        )
        return result.modified_count > 0

    # ---- Predictions ----
    async def create_prediction(self, prediction: Dict[str, Any]) -> Dict[str, Any]:
        doc = dict(prediction)
        try:
            await self.db.predictions.insert_one(doc)
        except DuplicateKeyError:
            raise DuplicateRecordError("Prediction already submitted for this over.")
        return _strip_mongo_id(doc) or {}

    async def get_pending_predictions(
        self, match_id: str, cycle: int, innings: int, over: int
    ) -> List[Dict[str, Any]]:
        cursor = self.db.predictions.find(
            {
                "match_id": match_id,
                "cycle": int(cycle),
                "innings": int(innings),
                "over": int(over),
                "status": "pending",
            }
        )
        return [_strip_mongo_id(d) for d in await cursor.to_list(length=5000) if d]

    async def mark_prediction_scored(
        self,
        prediction_id: str,
        actual_runs: int,
        actual_bucket: str,
        points: int,
        outcome: str,
        scored_at: str,
    ) -> Optional[Dict[str, Any]]:
        doc = await self.db.predictions.find_one_and_update(
            {"id": prediction_id, "status": "pending"},
            {
                "$set": {
                    "status": "scored",
                    "actual_runs": int(actual_runs),
                    "actual_bucket": actual_bucket,
                    "points": int(points),
                    "outcome": outcome,
                    "scored_at": scored_at,
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return _strip_mongo_id(doc)

    async def get_user_predictions(
        self, user_id: str, match_id: Optional[str] = None, limit: int = 100
    ) -> List[Dict[str, Any]]:
        query: Dict[str, Any] = {"user_id": user_id}
        if match_id:
            query["match_id"] = match_id
        cursor = (
            self.db.predictions.find(query)
            .sort("created_at", DESCENDING)
            .limit(limit)
        )
        return [_strip_mongo_id(d) for d in await cursor.to_list(length=limit) if d]

    async def get_match_predictions(self, match_id: str) -> List[Dict[str, Any]]:
        cursor = self.db.predictions.find({"match_id": match_id})
        return [_strip_mongo_id(d) for d in await cursor.to_list(length=10000) if d]

    # ---- Chat ----
    async def insert_chat_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        doc = dict(message)
        await self.db.chat_messages.insert_one(doc)
        return _strip_mongo_id(doc) or {}

    async def get_chat_messages(self, match_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        cursor = (
            self.db.chat_messages.find({"match_id": match_id})
            .sort("created_at", DESCENDING)
            .limit(limit)
        )
        items = [_strip_mongo_id(d) for d in await cursor.to_list(length=limit) if d]
        items.reverse()
        return items

    # ---- Cricket IQ ----
    async def upsert_iq_question(self, question: Dict[str, Any]) -> Dict[str, Any]:
        doc = dict(question)
        await self.db.iq_questions.replace_one(
            {
                "match_id": doc["match_id"],
                "cycle": int(doc.get("cycle", 1)),
                "innings": int(doc["innings"]),
                "over": int(doc["over"]),
            },
            doc,
            upsert=True,
        )
        return doc

    async def get_iq_questions(self, match_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        cursor = (
            self.db.iq_questions.find({"match_id": match_id})
            .sort("created_at", DESCENDING)
            .limit(limit)
        )
        return [_strip_mongo_id(d) for d in await cursor.to_list(length=limit) if d]

    async def get_iq_question(
        self, match_id: str, cycle: int, innings: int, over: int
    ) -> Optional[Dict[str, Any]]:
        doc = await self.db.iq_questions.find_one(
            {
                "match_id": match_id,
                "cycle": int(cycle),
                "innings": int(innings),
                "over": int(over),
            }
        )
        return _strip_mongo_id(doc)

    async def create_iq_answer(self, answer: Dict[str, Any]) -> Dict[str, Any]:
        doc = dict(answer)
        try:
            await self.db.iq_answers.insert_one(doc)
        except DuplicateKeyError:
            raise DuplicateRecordError("You already answered this Cricket IQ question.")
        return _strip_mongo_id(doc) or {}

    async def get_user_iq_answers(
        self, user_id: str, match_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        query: Dict[str, Any] = {"user_id": user_id}
        if match_id:
            query["match_id"] = match_id
        cursor = self.db.iq_answers.find(query)
        return [_strip_mongo_id(d) for d in await cursor.to_list(length=2000) if d]

    async def get_match_iq_answers(self, match_id: str) -> List[Dict[str, Any]]:
        cursor = self.db.iq_answers.find({"match_id": match_id})
        return [_strip_mongo_id(d) for d in await cursor.to_list(length=10000) if d]

    # ---- Recaps ----
    async def upsert_innings_recap(self, recap: Dict[str, Any]) -> Dict[str, Any]:
        doc = dict(recap)
        await self.db.innings_recaps.replace_one(
            {
                "match_id": doc["match_id"],
                "cycle": int(doc.get("cycle", 1)),
                "innings": int(doc["innings"]),
            },
            doc,
            upsert=True,
        )
        return doc

    async def get_innings_recaps(self, match_id: str, cycle: int) -> List[Dict[str, Any]]:
        cursor = self.db.innings_recaps.find(
            {"match_id": match_id, "cycle": int(cycle)}
        ).sort("innings", ASCENDING)
        return [_strip_mongo_id(d) for d in await cursor.to_list(length=4) if d]
