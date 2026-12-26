import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.db.base import DatabaseStore
from app.services.ai_service import AIService
from app.services.cricket_engine import (
    DEMO_MATCH_TEMPLATE,
    generate_next_delivery,
    reconstruct_scoreboard,
)
from app.services.cricket_iq import generate_iq_question_for_over
from app.services.match_pulse import compute_match_pulse
from app.services.prediction_service import score_over_predictions
from app.services.recap_service import generate_and_build_innings_recap
from app.services.ws_hub import WebSocketHub

logger = get_logger(__name__)


class MatchSimulator:
    """
    Event-driven continuous match simulator.
    Guarantees every delivery is persisted with a unique increasing `seq`
    BEFORE broadcasting via WebSocket, and AI commentary runs strictly
    asynchronously so it NEVER blocks live deliveries.
    """

    def __init__(
        self,
        db: DatabaseStore,
        hub: WebSocketHub,
        ai: AIService,
        demo_match_id: str = "demo",
        interval_seconds: float = 3.0,
    ) -> None:
        self.db = db
        self.hub = hub
        self.ai = ai
        self.demo_match_id = demo_match_id
        self.interval_seconds = max(0.5, float(interval_seconds))
        self._task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()
        self._match_locks: Dict[str, asyncio.Lock] = {}
        self._bg_tasks: set[asyncio.Task] = set()

    def _get_lock(self, match_id: str) -> asyncio.Lock:
        if match_id not in self._match_locks:
            self._match_locks[match_id] = asyncio.Lock()
        return self._match_locks[match_id]

    async def ensure_demo_match(self) -> Dict[str, Any]:
        existing = await self.db.get_match(self.demo_match_id)
        if existing:
            return existing
        doc = {
            **DEMO_MATCH_TEMPLATE,
            "match_id": self.demo_match_id,
            "cycle": 1,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        await self.db.upsert_match(doc)
        logger.info("Seeded demo match.", extra={"extra_data": {"match_id": self.demo_match_id}})
        # Pre-seed a few opening balls (6 balls = 1 completed over) only if DB is completely empty
        latest = await self.db.get_latest_delivery(self.demo_match_id)
        if not latest:
            for _ in range(3):
                await self.step_match(self.demo_match_id, emit_ws=False, trigger_ai=False)
        return doc

    async def start(self) -> None:
        await self.ensure_demo_match()
        self._stop_event.clear()
        self._task = asyncio.create_task(self._run_loop())
        logger.info(
            "Background demo simulator started.",
            extra={
                "extra_data": {
                    "match_id": self.demo_match_id,
                    "interval_seconds": self.interval_seconds,
                }
            },
        )

    async def stop(self) -> None:
        self._stop_event.set()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        for t in list(self._bg_tasks):
            t.cancel()
        self._bg_tasks.clear()

    def _spawn_bg(self, coro) -> None:
        task = asyncio.create_task(coro)
        self._bg_tasks.add(task)
        task.add_done_callback(self._bg_tasks.discard)

    async def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                await self.step_match(self.demo_match_id, emit_ws=True, trigger_ai=True)
            except asyncio.CancelledError:
                return
            except Exception as exc:
                logger.error(f"Simulator step failed for {self.demo_match_id}: {exc}", exc_info=True)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=self.interval_seconds)
                return
            except asyncio.TimeoutError:
                continue

    async def _async_commentary(self, match_id: str, seq: int, delivery: Dict[str, Any]) -> None:
        try:
            commentary, source = await self.ai.generate_commentary(delivery)
            await self.db.update_delivery_commentary(match_id, seq, commentary, source)
            await self.hub.publish(
                match_id,
                {
                    "type": "commentary",
                    "match_id": match_id,
                    "seq": seq,
                    "commentary": commentary,
                    "commentary_source": source,
                },
            )
        except Exception as exc:
            logger.warning(f"Async commentary failed for {match_id} seq {seq}: {exc}")

    async def _async_innings_recap(
        self, match_id: str, cycle: int, innings_summary: Dict[str, Any]
    ) -> None:
        try:
            recap = await generate_and_build_innings_recap(self.ai, match_id, cycle, innings_summary)
            await self.db.upsert_innings_recap(recap)
            await self.hub.publish(
                match_id,
                {
                    "type": "recap",
                    "match_id": match_id,
                    "cycle": cycle,
                    "innings": recap["innings"],
                    "recap": recap,
                },
            )
        except Exception as exc:
            logger.warning(f"Async innings recap failed for {match_id}: {exc}")

    async def step_match(
        self,
        match_id: str,
        emit_ws: bool = True,
        trigger_ai: bool = True,
    ) -> Dict[str, Any]:
        """
        Advance match by one delivery atomically:
        1. Persist delivery with unique increasing seq BEFORE broadcasting.
        2. Broadcast `ball` event immediately (never blocked by AI).
        3. Compute & broadcast deterministic Match Pulse.
        4. Score pending predictions & generate Cricket IQ question on over completion.
        5. Schedule async AI commentary & innings recap.
        """
        lock = self._get_lock(match_id)
        async with lock:
            match = await self.db.get_match(match_id)
            if not match:
                raise ValueError(f"Match '{match_id}' not found.")

            current_cycle = int(match.get("cycle", 1))
            cycle_deliveries = await self.db.get_deliveries_for_cycle(match_id, current_cycle)
            next_seq = await self.db.next_delivery_seq(match_id)

            delivery, new_sb, meta = generate_next_delivery(
                match=match,
                cycle_deliveries=cycle_deliveries,
                next_seq=next_seq,
                current_cycle=current_cycle,
            )

            # Save compact scoreboard snapshot inside delivery so replay immediately restores UI
            delivery["scoreboard_snapshot"] = new_sb
            # If AI is disabled or skipped during seed, fill deterministic fallback commentary immediately
            if not trigger_ai:
                delivery["commentary"] = self.ai._fallback_commentary(delivery)
                delivery["commentary_source"] = "fallback"

            # CRITICAL: Persist delivery BEFORE broadcast!
            saved_delivery = await self.db.insert_delivery(delivery)

            # Persist updated match metadata (cycle, seq, status)
            match["cycle"] = meta["cycle"]
            match["seq"] = next_seq
            match["status"] = new_sb["status"]
            match["updated_at"] = datetime.now(timezone.utc).isoformat()
            await self.db.upsert_match(match)

            # Compute deterministic Match Pulse
            all_cycle = (
                [] if meta["new_cycle_started"] else cycle_deliveries
            ) + [saved_delivery]
            pulse = compute_match_pulse(all_cycle)

            # Broadcast `ball` immediately (ZERO AI blocking!)
            if emit_ws:
                await self.hub.publish(
                    match_id,
                    {
                        "type": "ball",
                        "match_id": match_id,
                        "seq": next_seq,
                        "replay": False,
                        "delivery": saved_delivery,
                        "commentary": saved_delivery.get("commentary"),
                        "commentary_source": saved_delivery.get("commentary_source"),
                        "scoreboard": new_sb,
                        "pulse": pulse,
                    },
                )

            # On over completion: score predictions & generate Cricket IQ question
            scored_predictions: List[Dict[str, Any]] = []
            iq_question: Optional[Dict[str, Any]] = None
            if meta["over_completed"]:
                scored_predictions = await score_over_predictions(
                    db=self.db,
                    match_id=match_id,
                    cycle=meta["cycle"],
                    innings=meta["completed_over_innings"],
                    over=meta["completed_over"],
                    actual_runs=meta["completed_over_runs"],
                )
                iq_question = await generate_iq_question_for_over(
                    db=self.db,
                    match_id=match_id,
                    cycle=meta["cycle"],
                    innings=meta["completed_over_innings"],
                    over=meta["completed_over"],
                    cycle_deliveries=all_cycle,
                )
                if emit_ws:
                    await self.hub.publish(
                        match_id,
                        {
                            "type": "prediction_scored",
                            "match_id": match_id,
                            "cycle": meta["cycle"],
                            "innings": meta["completed_over_innings"],
                            "over": meta["completed_over"],
                            "actual_runs": meta["completed_over_runs"],
                            "scored_count": len(scored_predictions),
                        },
                    )
                    if iq_question:
                        safe_q = {k: v for k, v in iq_question.items() if k != "correct_index"}
                        await self.hub.publish(
                            match_id,
                            {
                                "type": "iq",
                                "match_id": match_id,
                                "question": safe_q,
                            },
                        )

            # Innings transition recap (async)
            if meta["completed_innings"] is not None:
                inn_idx = meta["completed_innings"] - 1
                if inn_idx < len(new_sb["innings"]):
                    inn_summary = new_sb["innings"][inn_idx]
                    self._spawn_bg(
                        self._async_innings_recap(match_id, meta["cycle"], inn_summary)
                    )

            # Schedule non-blocking AI commentary
            if trigger_ai:
                self._spawn_bg(self._async_commentary(match_id, next_seq, saved_delivery))

            return {
                "delivery": saved_delivery,
                "scoreboard": new_sb,
                "pulse": pulse,
                "meta": meta,
                "scored_predictions": len(scored_predictions),
            }

    async def get_match_snapshot(self, match_id: str) -> Dict[str, Any]:
        match = await self.db.get_match(match_id)
        if not match:
            raise ValueError(f"Match '{match_id}' not found.")
        cycle = int(match.get("cycle", 1))
        cycle_deliveries = await self.db.get_deliveries_for_cycle(match_id, cycle)
        sb = reconstruct_scoreboard(match, cycle_deliveries, cycle=cycle)
        pulse = compute_match_pulse(cycle_deliveries)
        return {
            "match": match,
            "scoreboard": sb,
            "deliveries": cycle_deliveries,
            "pulse": pulse,
        }
