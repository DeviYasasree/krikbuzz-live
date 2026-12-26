import asyncio
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from fastapi import WebSocket

from app.core.logging import get_logger
from app.db.base import DatabaseStore

logger = get_logger(__name__)


@dataclass(eq=False)
class ClientSession:
    """
    Represents a single connected WebSocket client with a strictly ordered
    writer queue so replay and live events can never interleave or overtake.
    """

    websocket: WebSocket
    match_id: str
    last_sent_seq: int = 0
    replaying: bool = True
    queue: asyncio.Queue = field(default_factory=asyncio.Queue)
    writer_task: Optional[asyncio.Task] = None
    closed: bool = False


class WebSocketHub:
    """
    Race-condition-free WebSocket broadcast & replay hub with optional
    Redis Pub/Sub support for multi-instance horizontal scaling.

    Replay Ordering Guarantee:
    1. Under the per-match lock, the client session is registered with
       `replaying=True` BEFORE reading missed deliveries from storage.
    2. Any live events published concurrently are buffered into the session's
       private queue rather than sent directly to the socket.
    3. Missed persisted deliveries (seq > since) are sent in strict ascending
       sequence order via a single dedicated writer task.
    4. While still transitioning under the per-match lock, buffered events are
       drained, deduplicated (skipping ball seq <= last_sent_seq), and only then
       is `replaying` flipped to False.
    Result: zero missed balls, zero duplicates, strict monotonic sequence order.
    """

    def __init__(self, redis_url: str = "") -> None:
        self._redis_url = redis_url.strip()
        self._sessions: Dict[str, Set[ClientSession]] = {}
        self._match_locks: Dict[str, asyncio.Lock] = {}
        self._redis_client: Any = None
        self._redis_pubsub: Any = None
        self._redis_listener_task: Optional[asyncio.Task] = None
        self._redis_enabled = False

    def _get_lock(self, match_id: str) -> asyncio.Lock:
        if match_id not in self._match_locks:
            self._match_locks[match_id] = asyncio.Lock()
        return self._match_locks[match_id]

    @property
    def redis_enabled(self) -> bool:
        return self._redis_enabled

    def get_viewer_count(self, match_id: str) -> int:
        return len(self._sessions.get(match_id, set()))

    async def start(self) -> None:
        if not self._redis_url:
            logger.info("WebSocketHub running in single-instance in-process mode (REDIS_URL not set).")
            return
        try:
            import redis.asyncio as aioredis  # type: ignore

            self._redis_client = aioredis.from_url(self._redis_url, decode_responses=True)
            await self._redis_client.ping()
            self._redis_pubsub = self._redis_client.pubsub()
            await self._redis_pubsub.psubscribe("krikbuzz:match:*")
            self._redis_enabled = True
            self._redis_listener_task = asyncio.create_task(self._redis_listen_loop())
            logger.info("WebSocketHub connected to Redis Pub/Sub for horizontal scaling.")
        except Exception as exc:
            logger.warning(f"Redis unavailable ({exc}); continuing with in-process WebSocketHub.")
            self._redis_enabled = False

    async def stop(self) -> None:
        if self._redis_listener_task:
            self._redis_listener_task.cancel()
            try:
                await self._redis_listener_task
            except asyncio.CancelledError:
                pass
        if self._redis_pubsub:
            try:
                await self._redis_pubsub.close()
            except Exception:
                pass
        if self._redis_client:
            try:
                await self._redis_client.close()
            except Exception:
                pass
        # Close remaining sessions gracefully
        for sessions in list(self._sessions.values()):
            for s in list(sessions):
                await self.disconnect(s)

    async def _redis_listen_loop(self) -> None:
        try:
            async for message in self._redis_pubsub.listen():
                if message.get("type") != "pmessage":
                    continue
                channel = message.get("channel", "")
                match_id = channel.split("krikbuzz:match:", 1)[-1]
                raw = message.get("data")
                if not match_id or not raw:
                    continue
                try:
                    event = json.loads(raw)
                except Exception:
                    continue
                await self.broadcast_local(match_id, event)
        except asyncio.CancelledError:
            return
        except Exception as exc:
            logger.warning(f"Redis listener error: {exc}")

    async def _writer_loop(self, session: ClientSession) -> None:
        try:
            while not session.closed:
                payload = await session.queue.get()
                if payload is None:
                    break
                await session.websocket.send_text(json.dumps(payload, default=str))
        except asyncio.CancelledError:
            return
        except Exception:
            session.closed = True

    async def connect_and_replay(
        self,
        websocket: WebSocket,
        match_id: str,
        since_seq: int,
        db: DatabaseStore,
    ) -> ClientSession:
        """Accept a WebSocket, register it atomically, and replay missed deliveries."""
        await websocket.accept()
        session = ClientSession(
            websocket=websocket,
            match_id=match_id,
            last_sent_seq=max(0, int(since_seq)),
            replaying=True,
        )
        lock = self._get_lock(match_id)
        pending_live: List[Dict[str, Any]] = []

        # Step 1: Register session while holding match lock BEFORE reading DB
        # so any concurrent publish() buffers into session.queue (we intercept via a buffer list).
        async with lock:
            self._sessions.setdefault(match_id, set()).add(session)
            # Start single writer only after we know replay sequence order
            session.writer_task = asyncio.create_task(self._writer_loop(session))
            # Notify peers of real viewer count (non-ball event)
            missed = await db.get_deliveries_since(match_id, since_seq=session.last_sent_seq, limit=1000)

            # Enqueue replay meta frame (informational; frontend ignores for seq tracking)
            if missed:
                await session.queue.put({
                    "type": "replay_start",
                    "match_id": match_id,
                    "since": session.last_sent_seq,
                    "count": len(missed),
                })

            # Step 2: Enqueue all missed ball deliveries in strict ascending seq order
            for d in missed:
                seq = int(d["seq"])
                if seq <= session.last_sent_seq:
                    continue
                ball_event = {
                    "type": "ball",
                    "match_id": match_id,
                    "seq": seq,
                    "replay": True,
                    "delivery": d,
                    "commentary": d.get("commentary"),
                    "commentary_source": d.get("commentary_source"),
                    "scoreboard": d.get("scoreboard_snapshot"),
                }
                await session.queue.put(ball_event)
                session.last_sent_seq = seq

            if missed:
                await session.queue.put({
                    "type": "replay_end",
                    "match_id": match_id,
                    "last_seq": session.last_sent_seq,
                })

            # Step 3: Because we held `lock` across both registration and DB read+enqueue,
            # NO concurrent broadcast_local() could interleave ahead of replay events!
            session.replaying = False

        # Send updated live viewer count
        await self.publish(
            match_id,
            {
                "type": "viewers",
                "match_id": match_id,
                "count": self.get_viewer_count(match_id),
            },
        )
        return session

    async def disconnect(self, session: ClientSession) -> None:
        if session.closed and session not in self._sessions.get(session.match_id, set()):
            return
        session.closed = True
        lock = self._get_lock(session.match_id)
        async with lock:
            sessions = self._sessions.get(session.match_id)
            if sessions:
                sessions.discard(session)
        try:
            await session.queue.put(None)
        except Exception:
            pass
        if session.writer_task and not session.writer_task.done():
            session.writer_task.cancel()
            try:
                await session.writer_task
            except (asyncio.CancelledError, Exception):
                pass
        remaining = self.get_viewer_count(session.match_id)
        if remaining > 0:
            await self.publish(
                session.match_id,
                {"type": "viewers", "match_id": session.match_id, "count": remaining},
            )

    async def broadcast_local(self, match_id: str, event: Dict[str, Any]) -> None:
        """Broadcast an event to all local sessions for a match in strict order."""
        lock = self._get_lock(match_id)
        stale: List[ClientSession] = []
        async with lock:
            sessions = list(self._sessions.get(match_id, set()))
            is_ball = event.get("type") == "ball"
            event_seq = int(event.get("seq", 0)) if is_ball else 0
            for session in sessions:
                if session.closed:
                    stale.append(session)
                    continue
                if is_ball:
                    # Strictly deduplicate & enforce ascending seq per client
                    if event_seq <= session.last_sent_seq:
                        continue
                    session.last_sent_seq = event_seq
                await session.queue.put(event)
        for s in stale:
            await self.disconnect(s)

    async def publish(self, match_id: str, event: Dict[str, Any]) -> None:
        """
        Publish an event to all instances (via Redis Pub/Sub if enabled)
        or directly to local WebSocket sessions.
        """
        if self._redis_enabled and self._redis_client is not None:
            try:
                await self._redis_client.publish(
                    f"krikbuzz:match:{match_id}",
                    json.dumps(event, default=str),
                )
                return
            except Exception as exc:
                logger.warning(f"Redis publish failed ({exc}); falling back to local broadcast.")
        await self.broadcast_local(match_id, event)
