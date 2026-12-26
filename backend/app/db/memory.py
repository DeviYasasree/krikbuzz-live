import asyncio
import copy
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.db.base import DatabaseStore, DuplicateRecordError


class MemoryStore(DatabaseStore):
    """
    Async in-memory repository mirroring MongoDB Atlas unique constraints and
    atomic sequence counters. Used when MONGODB_URI is unset or in unit tests.
    """

    mode = "memory"

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._users: Dict[str, Dict[str, Any]] = {}
        self._users_by_email: Dict[str, str] = {}
        self._matches: Dict[str, Dict[str, Any]] = {}
        self._counters: Dict[str, int] = {}
        self._deliveries: Dict[str, List[Dict[str, Any]]] = {}
        self._delivery_keys: set[Tuple[str, int]] = set()
        self._predictions: Dict[str, Dict[str, Any]] = {}
        self._prediction_keys: set[Tuple[str, str, int, int, int]] = set()
        self._chat: Dict[str, List[Dict[str, Any]]] = {}
        self._iq_questions: Dict[Tuple[str, int, int, int], Dict[str, Any]] = {}
        self._iq_answers: Dict[Tuple[str, str, int, int, int], Dict[str, Any]] = {}
        self._recaps: Dict[Tuple[str, int, int], Dict[str, Any]] = {}

    async def connect(self) -> None:
        return None

    async def close(self) -> None:
        return None

    # ---- Users ----
    async def create_user(self, user: Dict[str, Any]) -> Dict[str, Any]:
        async with self._lock:
            email = user["email"].lower()
            if email in self._users_by_email:
                raise DuplicateRecordError("Email already registered.")
            doc = copy.deepcopy(user)
            doc["email"] = email
            self._users[doc["id"]] = doc
            self._users_by_email[email] = doc["id"]
            return copy.deepcopy(doc)

    async def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        async with self._lock:
            uid = self._users_by_email.get(email.lower())
            if not uid:
                return None
            return copy.deepcopy(self._users.get(uid))

    async def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        async with self._lock:
            doc = self._users.get(user_id)
            return copy.deepcopy(doc) if doc else None

    async def upsert_admin_user(self, email: str, password_hash: str, name: str) -> Dict[str, Any]:
        async with self._lock:
            key = email.lower()
            uid = self._users_by_email.get(key)
            if uid and uid in self._users:
                self._users[uid]["role"] = "admin"
                self._users[uid]["password_hash"] = password_hash
                self._users[uid]["name"] = name
                return copy.deepcopy(self._users[uid])
            doc = {
                "id": str(uuid.uuid4()),
                "email": key,
                "name": name,
                "role": "admin",
                "password_hash": password_hash,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self._users[doc["id"]] = doc
            self._users_by_email[key] = doc["id"]
            return copy.deepcopy(doc)

    # ---- Matches ----
    async def upsert_match(self, match: Dict[str, Any]) -> Dict[str, Any]:
        async with self._lock:
            doc = copy.deepcopy(match)
            self._matches[doc["match_id"]] = doc
            return copy.deepcopy(doc)

    async def get_match(self, match_id: str) -> Optional[Dict[str, Any]]:
        async with self._lock:
            doc = self._matches.get(match_id)
            return copy.deepcopy(doc) if doc else None

    async def list_matches(self) -> List[Dict[str, Any]]:
        async with self._lock:
            return [copy.deepcopy(m) for m in self._matches.values()]

    # ---- Counters & Deliveries ----
    async def next_delivery_seq(self, match_id: str) -> int:
        async with self._lock:
            val = self._counters.get(match_id, 0) + 1
            self._counters[match_id] = val
            return val

    async def insert_delivery(self, delivery: Dict[str, Any]) -> Dict[str, Any]:
        async with self._lock:
            mid = delivery["match_id"]
            seq = int(delivery["seq"])
            if (mid, seq) in self._delivery_keys:
                raise DuplicateRecordError(f"Duplicate delivery seq {seq} for match {mid}.")
            doc = copy.deepcopy(delivery)
            self._delivery_keys.add((mid, seq))
            self._deliveries.setdefault(mid, []).append(doc)
            self._deliveries[mid].sort(key=lambda d: d["seq"])
            if seq > self._counters.get(mid, 0):
                self._counters[mid] = seq
            return copy.deepcopy(doc)

    async def get_deliveries_since(
        self, match_id: str, since_seq: int = 0, limit: int = 500
    ) -> List[Dict[str, Any]]:
        async with self._lock:
            items = self._deliveries.get(match_id, [])
            filtered = [d for d in items if d["seq"] > since_seq]
            filtered.sort(key=lambda d: d["seq"])
            return [copy.deepcopy(d) for d in filtered[:limit]]

    async def get_deliveries_for_cycle(
        self, match_id: str, cycle: int, innings: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        async with self._lock:
            items = self._deliveries.get(match_id, [])
            filtered = [
                d
                for d in items
                if d.get("cycle", 1) == cycle
                and (innings is None or d.get("innings") == innings)
            ]
            filtered.sort(key=lambda d: d["seq"])
            return [copy.deepcopy(d) for d in filtered]

    async def get_latest_delivery(self, match_id: str) -> Optional[Dict[str, Any]]:
        async with self._lock:
            items = self._deliveries.get(match_id, [])
            if not items:
                return None
            return copy.deepcopy(items[-1])

    async def update_delivery_commentary(
        self, match_id: str, seq: int, commentary: str, commentary_source: str
    ) -> bool:
        async with self._lock:
            for d in self._deliveries.get(match_id, []):
                if d["seq"] == seq:
                    d["commentary"] = commentary
                    d["commentary_source"] = commentary_source
                    return True
            return False

    # ---- Predictions ----
    async def create_prediction(self, prediction: Dict[str, Any]) -> Dict[str, Any]:
        async with self._lock:
            key = (
                prediction["match_id"],
                prediction["user_id"],
                int(prediction.get("cycle", 1)),
                int(prediction["innings"]),
                int(prediction["over"]),
            )
            if key in self._prediction_keys:
                raise DuplicateRecordError("Prediction already submitted for this over.")
            doc = copy.deepcopy(prediction)
            self._prediction_keys.add(key)
            self._predictions[doc["id"]] = doc
            return copy.deepcopy(doc)

    async def get_pending_predictions(
        self, match_id: str, cycle: int, innings: int, over: int
    ) -> List[Dict[str, Any]]:
        async with self._lock:
            return [
                copy.deepcopy(p)
                for p in self._predictions.values()
                if p["match_id"] == match_id
                and int(p.get("cycle", 1)) == cycle
                and int(p["innings"]) == innings
                and int(p["over"]) == over
                and p["status"] == "pending"
            ]

    async def mark_prediction_scored(
        self,
        prediction_id: str,
        actual_runs: int,
        actual_bucket: str,
        points: int,
        outcome: str,
        scored_at: str,
    ) -> Optional[Dict[str, Any]]:
        async with self._lock:
            p = self._predictions.get(prediction_id)
            if not p or p["status"] == "scored":
                return None
            p["status"] = "scored"
            p["actual_runs"] = actual_runs
            p["actual_bucket"] = actual_bucket
            p["points"] = points
            p["outcome"] = outcome
            p["scored_at"] = scored_at
            return copy.deepcopy(p)

    async def get_user_predictions(
        self, user_id: str, match_id: Optional[str] = None, limit: int = 100
    ) -> List[Dict[str, Any]]:
        async with self._lock:
            items = [
                copy.deepcopy(p)
                for p in self._predictions.values()
                if p["user_id"] == user_id
                and (match_id is None or p["match_id"] == match_id)
            ]
            items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            return items[:limit]

    async def get_match_predictions(self, match_id: str) -> List[Dict[str, Any]]:
        async with self._lock:
            return [
                copy.deepcopy(p)
                for p in self._predictions.values()
                if p["match_id"] == match_id
            ]

    # ---- Chat ----
    async def insert_chat_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        async with self._lock:
            mid = message["match_id"]
            doc = copy.deepcopy(message)
            self._chat.setdefault(mid, []).append(doc)
            # Keep memory bounded in dev mode while preserving recent messages
            if len(self._chat[mid]) > 500:
                self._chat[mid] = self._chat[mid][-500:]
            return copy.deepcopy(doc)

    async def get_chat_messages(self, match_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        async with self._lock:
            items = self._chat.get(match_id, [])
            return [copy.deepcopy(m) for m in items[-limit:]]

    # ---- Cricket IQ ----
    async def upsert_iq_question(self, question: Dict[str, Any]) -> Dict[str, Any]:
        async with self._lock:
            key = (
                question["match_id"],
                int(question.get("cycle", 1)),
                int(question["innings"]),
                int(question["over"]),
            )
            doc = copy.deepcopy(question)
            self._iq_questions[key] = doc
            return copy.deepcopy(doc)

    async def get_iq_questions(self, match_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        async with self._lock:
            items = [
                copy.deepcopy(q)
                for (mid, _, _, _), q in self._iq_questions.items()
                if mid == match_id
            ]
            items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            return items[:limit]

    async def get_iq_question(
        self, match_id: str, cycle: int, innings: int, over: int
    ) -> Optional[Dict[str, Any]]:
        async with self._lock:
            q = self._iq_questions.get((match_id, cycle, innings, over))
            return copy.deepcopy(q) if q else None

    async def create_iq_answer(self, answer: Dict[str, Any]) -> Dict[str, Any]:
        async with self._lock:
            key = (
                answer["match_id"],
                answer["user_id"],
                int(answer.get("cycle", 1)),
                int(answer["innings"]),
                int(answer["over"]),
            )
            if key in self._iq_answers:
                raise DuplicateRecordError("You already answered this Cricket IQ question.")
            doc = copy.deepcopy(answer)
            self._iq_answers[key] = doc
            return copy.deepcopy(doc)

    async def get_user_iq_answers(
        self, user_id: str, match_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        async with self._lock:
            return [
                copy.deepcopy(a)
                for a in self._iq_answers.values()
                if a["user_id"] == user_id
                and (match_id is None or a["match_id"] == match_id)
            ]

    async def get_match_iq_answers(self, match_id: str) -> List[Dict[str, Any]]:
        async with self._lock:
            return [
                copy.deepcopy(a)
                for a in self._iq_answers.values()
                if a["match_id"] == match_id
            ]

    # ---- Recaps ----
    async def upsert_innings_recap(self, recap: Dict[str, Any]) -> Dict[str, Any]:
        async with self._lock:
            key = (recap["match_id"], int(recap.get("cycle", 1)), int(recap["innings"]))
            doc = copy.deepcopy(recap)
            self._recaps[key] = doc
            return copy.deepcopy(doc)

    async def get_innings_recaps(self, match_id: str, cycle: int) -> List[Dict[str, Any]]:
        async with self._lock:
            items = [
                copy.deepcopy(r)
                for (mid, cyc, _), r in self._recaps.items()
                if mid == match_id and cyc == cycle
            ]
            items.sort(key=lambda x: x["innings"])
            return items
