"""Simple async token-bucket rate limiter."""

from __future__ import annotations

import asyncio
import time


class RateLimiter:
    def __init__(self, rate_per_sec: float | None) -> None:
        self.rate_per_sec = rate_per_sec
        self._lock = asyncio.Lock()
        self._next_time = 0.0

    async def acquire(self) -> None:
        if not self.rate_per_sec or self.rate_per_sec <= 0:
            return
        interval = 1.0 / self.rate_per_sec
        async with self._lock:
            now = time.monotonic()
            wait_for = self._next_time - now
            if wait_for > 0:
                await asyncio.sleep(wait_for)
                now = time.monotonic()
            self._next_time = max(now, self._next_time) + interval
