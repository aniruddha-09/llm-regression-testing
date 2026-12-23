"""Record/replay adapter that stores generations for deterministic CI."""

from __future__ import annotations

import json
from pathlib import Path

from llm_regression_testing.adapters.base import Adapter, AdapterError
from llm_regression_testing.hashing import cache_key
from llm_regression_testing.models import EvalCase, Generation


class CassetteAdapter:
    name = "cassette"

    def __init__(
        self,
        path: str | Path,
        *,
        inner: Adapter | None = None,
        mode: str = "replay",
        model: str = "cassette",
        prompt_version: str = "unspecified",
    ) -> None:
        if mode not in {"replay", "record", "auto"}:
            raise ValueError("cassette mode must be replay, record, or auto")
        self.path = Path(path)
        self.inner = inner
        self.mode = mode
        self.model = inner.model if inner is not None else model
        self.prompt_version = prompt_version
        self._store: dict[str, dict[str, object]] = {}
        if self.path.is_file():
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict):
                raise AdapterError(f"cassette must be a JSON object: {self.path}")
            self._store = loaded

    def _key(self, case: EvalCase, seed: int) -> str:
        return cache_key(
            adapter="cassette",
            model=self.model,
            prompt_version=self.prompt_version,
            case_id=case.id,
            user_input=case.input,
            context=list(case.context),
            seed=seed,
        )

    def _persist(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(self._store, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    async def generate(self, case: EvalCase, *, seed: int) -> Generation:
        key = self._key(case, seed)
        if key in self._store and self.mode in {"replay", "auto"}:
            return Generation.model_validate(self._store[key])
        if self.mode == "replay":
            raise AdapterError(f"cassette miss for case {case.id} ({key[:12]})")
        if self.inner is None:
            raise AdapterError("record/auto cassette requires an inner adapter")
        generation = await self.inner.generate(case, seed=seed)
        self._store[key] = generation.model_dump(mode="json")
        self._persist()
        return generation

    async def aclose(self) -> None:
        if self.inner is not None:
            await self.inner.aclose()
