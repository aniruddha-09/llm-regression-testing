"""On-disk generation cache keyed by adapter, model, prompt, and case."""

from __future__ import annotations

import json
from pathlib import Path

from llm_regression_testing.models import Generation


class GenerationCache:
    def __init__(self, directory: str | Path | None) -> None:
        self.directory = Path(directory) if directory else None
        if self.directory is not None:
            self.directory.mkdir(parents=True, exist_ok=True)

    def get(self, key: str) -> Generation | None:
        if self.directory is None:
            return None
        path = self.directory / f"{key}.json"
        if not path.is_file():
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        return Generation.model_validate(payload)

    def put(self, key: str, generation: Generation) -> None:
        if self.directory is None:
            return
        path = self.directory / f"{key}.json"
        path.write_text(generation.model_dump_json(indent=2) + "\n", encoding="utf-8")
