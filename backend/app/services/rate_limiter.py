import asyncio
import time
from collections import deque
from typing import Deque, Dict, Tuple


class ChatRateLimiter:
    """
    Server-side sliding-window rate limiter enforcing max N messages per user
    per W seconds (default: 5 messages / 10 seconds).
    """

    def __init__(self, max_messages: int = 5, window_seconds: int = 10) -> None:
        self.max_messages = max_messages
        self.window_seconds = window_seconds
        self._buckets: Dict[str, Deque[float]] = {}
        self._lock = asyncio.Lock()

    async def check_and_record(self, user_id: str) -> Tuple[bool, float]:
        """
        Return (allowed, retry_after_seconds).
        Thread/coroutine safe sliding-window check.
        """
        now = time.monotonic()
        cutoff = now - self.window_seconds
        async with self._lock:
            dq = self._buckets.setdefault(user_id, deque())
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= self.max_messages:
                retry_after = max(0.5, round(self.window_seconds - (now - dq[0]), 1))
                return False, retry_after
            dq.append(now)
            return True, 0.0
