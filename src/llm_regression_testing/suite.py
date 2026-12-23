"""Load and validate YAML test suites."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from llm_regression_testing.hashing import dataset_hash
from llm_regression_testing.models import Suite


class SuiteLoadError(ValueError):
    """Raised when a suite file cannot be parsed or validated."""


def load_suite_dict(payload: dict[str, Any]) -> Suite:
    try:
        return Suite.model_validate(payload)
    except Exception as exc:  # pydantic.ValidationError
        raise SuiteLoadError(str(exc)) from exc


def load_suite(path: str | Path) -> Suite:
    suite_path = Path(path)
    if not suite_path.is_file():
        raise SuiteLoadError(f"suite file not found: {suite_path}")
    try:
        raw = yaml.safe_load(suite_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise SuiteLoadError(f"invalid YAML in {suite_path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise SuiteLoadError(f"suite root must be a mapping: {suite_path}")
    return load_suite_dict(raw)


def suite_dataset_hash(suite: Suite) -> str:
    payload = suite.model_dump(mode="json")
    return dataset_hash(payload)


def dump_suite(suite: Suite, path: str | Path) -> None:
    Path(path).write_text(
        yaml.safe_dump(suite.model_dump(mode="json"), sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
