"""Retry helper with exponential backoff."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


async def retry_async(
    fn: Callable[[], Awaitable[T]],
    *,
    retries: int = 2,
    base_delay_s: float = 0.2,
    retry_on: tuple[type[BaseException], ...] = (Exception,),
) -> T:
    attempt = 0
    while True:
        try:
            return await fn()
        except retry_on:
            if attempt >= retries:
                raise
            delay = base_delay_s * (2**attempt)
            await asyncio.sleep(delay)
            attempt += 1
