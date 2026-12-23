"""Stable hashing for datasets, cache keys, and run identity."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_json(payload: Any) -> str:
    return sha256_text(canonical_json(payload))


def dataset_hash(suite_payload: dict[str, Any]) -> str:
    """Hash suite cases and version, ignoring runtime-only fields."""
    cases = suite_payload.get("cases", [])
    material = {
        "name": suite_payload.get("name"),
        "version": suite_payload.get("version"),
        "cases": cases,
    }
    return sha256_json(material)


def cache_key(
    *,
    adapter: str,
    model: str,
    prompt_version: str,
    case_id: str,
    user_input: str,
    context: list[str],
    seed: int,
) -> str:
    return sha256_json(
        {
            "adapter": adapter,
            "model": model,
            "prompt_version": prompt_version,
            "case_id": case_id,
            "input": user_input,
            "context": context,
            "seed": seed,
        }
    )
