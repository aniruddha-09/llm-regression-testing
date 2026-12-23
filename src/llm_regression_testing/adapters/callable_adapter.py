"""Adapter that wraps any sync or async Python callable."""

from __future__ import annotations

import inspect
import time
from collections.abc import Awaitable, Callable
from typing import Any

from llm_regression_testing.adapters.base import AdapterError
from llm_regression_testing.models import EvalCase, Generation, TokenUsage

CallableTarget = Callable[[EvalCase], Any] | Callable[[EvalCase], Awaitable[Any]]


class CallableAdapter:
    name = "callable"

    def __init__(self, fn: CallableTarget, *, model: str = "callable") -> None:
        self.fn = fn
        self.model = model

    async def generate(self, case: EvalCase, *, seed: int) -> Generation:
        started = time.perf_counter()
        try:
            result = self.fn(case)
            if inspect.isawaitable(result):
                result = await result
        except Exception as exc:
            raise AdapterError(f"callable target failed: {exc}") from exc
        latency_ms = (time.perf_counter() - started) * 1000.0
        return _coerce_generation(result, latency_ms=latency_ms, model=self.model, case=case)

    async def aclose(self) -> None:
        return None


def _coerce_generation(result: Any, *, latency_ms: float, model: str, case: EvalCase) -> Generation:
    if isinstance(result, Generation):
        if result.latency_ms <= 0:
            return result.model_copy(update={"latency_ms": latency_ms})
        return result
    if isinstance(result, str):
        return Generation(
            text=result,
            latency_ms=latency_ms,
            usage=TokenUsage(),
            retrieved_context=list(case.context),
            model=model,
        )
    if isinstance(result, dict):
        text = str(result.get("text") or result.get("answer") or "")
        usage = TokenUsage(
            prompt_tokens=int(result.get("prompt_tokens") or 0),
            completion_tokens=int(result.get("completion_tokens") or 0),
        )
        context = result.get("retrieved_context") or case.context
        return Generation(
            text=text,
            latency_ms=float(result.get("latency_ms") or latency_ms),
            usage=usage,
            cost_usd=float(result.get("cost_usd") or 0.0),
            raw=result,
            retrieved_context=list(context),
            model=str(result.get("model") or model),
        )
    raise AdapterError(f"callable returned unsupported type: {type(result)!r}")
