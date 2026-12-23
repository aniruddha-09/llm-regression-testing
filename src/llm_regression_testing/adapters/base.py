"""Adapter protocol and shared helpers."""

from __future__ import annotations

from typing import Protocol

from llm_regression_testing.models import EvalCase, Generation


class AdapterError(RuntimeError):
    """Raised when a target cannot produce a generation."""


class Adapter(Protocol):
    name: str
    model: str

    async def generate(self, case: EvalCase, *, seed: int) -> Generation:
        """Return a generation for one test case."""

    async def aclose(self) -> None:
        """Release network or process resources."""
