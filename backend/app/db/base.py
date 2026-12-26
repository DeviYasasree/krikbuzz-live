from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class DuplicateRecordError(Exception):
    """Raised when a unique constraint is violated."""


class DatabaseStore(ABC):
    """Async repository interface implemented by MongoDB Atlas and In-Memory stores."""

    mode: str = "abstract"

    @abstractmethod
    async def connect(self) -> None: ...

    @abstractmethod
    async def close(self) -> None: ...

    # ---- Users ----
    @abstractmethod
    async def create_user(self, user: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    async def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    async def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    async def upsert_admin_user(self, email: str, password_hash: str, name: str) -> Dict[str, Any]: ...

    # ---- Matches ----
    @abstractmethod
    async def upsert_match(self, match: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    async def get_match(self, match_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    async def list_matches(self) -> List[Dict[str, Any]]: ...

    # ---- Counters & Deliveries ----
    @abstractmethod
    async def next_delivery_seq(self, match_id: str) -> int: ...

    @abstractmethod
    async def insert_delivery(self, delivery: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    async def get_deliveries_since(
        self, match_id: str, since_seq: int = 0, limit: int = 500
    ) -> List[Dict[str, Any]]: ...

    @abstractmethod
    async def get_deliveries_for_cycle(
        self, match_id: str, cycle: int, innings: Optional[int] = None
    ) -> List[Dict[str, Any]]: ...

    @abstractmethod
    async def get_latest_delivery(self, match_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    async def update_delivery_commentary(
        self, match_id: str, seq: int, commentary: str, commentary_source: str
    ) -> bool: ...

    # ---- Predictions ----
    @abstractmethod
    async def create_prediction(self, prediction: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    async def get_pending_predictions(
        self, match_id: str, cycle: int, innings: int, over: int
    ) -> List[Dict[str, Any]]: ...

    @abstractmethod
    async def mark_prediction_scored(
        self,
        prediction_id: str,
        actual_runs: int,
        actual_bucket: str,
        points: int,
        outcome: str,
        scored_at: str,
    ) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    async def get_user_predictions(
        self, user_id: str, match_id: Optional[str] = None, limit: int = 100
    ) -> List[Dict[str, Any]]: ...

    @abstractmethod
    async def get_match_predictions(self, match_id: str) -> List[Dict[str, Any]]: ...

    # ---- Chat ----
    @abstractmethod
    async def insert_chat_message(self, message: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    async def get_chat_messages(self, match_id: str, limit: int = 100) -> List[Dict[str, Any]]: ...

    # ---- Cricket IQ ----
    @abstractmethod
    async def upsert_iq_question(self, question: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    async def get_iq_questions(self, match_id: str, limit: int = 10) -> List[Dict[str, Any]]: ...

    @abstractmethod
    async def get_iq_question(
        self, match_id: str, cycle: int, innings: int, over: int
    ) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    async def create_iq_answer(self, answer: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    async def get_user_iq_answers(
        self, user_id: str, match_id: Optional[str] = None
    ) -> List[Dict[str, Any]]: ...

    @abstractmethod
    async def get_match_iq_answers(self, match_id: str) -> List[Dict[str, Any]]: ...

    # ---- Recaps ----
    @abstractmethod
    async def upsert_innings_recap(self, recap: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    async def get_innings_recaps(self, match_id: str, cycle: int) -> List[Dict[str, Any]]: ...
