from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from llm_regression_testing.hashing import cache_key, dataset_hash, sha256_text
from llm_regression_testing.models import EvalCase, Suite
from llm_regression_testing.suite import SuiteLoadError, dump_suite, load_suite, suite_dataset_hash
from tests.conftest import make_case, make_suite


def test_blank_case_id_rejected() -> None:
    with pytest.raises(ValueError):
        EvalCase(id="  ", input="hello")


def test_duplicate_case_ids_rejected() -> None:
    with pytest.raises(ValueError):
        Suite(name="s", version="1", cases=[make_case(), make_case()])


def test_empty_suite_rejected() -> None:
    with pytest.raises(ValueError):
        Suite(name="s", version="1", cases=[])


def test_load_suite_roundtrip(tmp_path: Path) -> None:
    suite = make_suite()
    path = tmp_path / "suite.yaml"
    dump_suite(suite, path)
    loaded = load_suite(path)
    assert loaded.name == "demo"
    assert loaded.cases[0].id == "case-1"
    assert suite_dataset_hash(loaded) == suite_dataset_hash(suite)


def test_load_suite_missing_file(tmp_path: Path) -> None:
    with pytest.raises(SuiteLoadError):
        load_suite(tmp_path / "missing.yaml")


def test_load_suite_invalid_yaml(tmp_path: Path) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text(":\n  -", encoding="utf-8")
    with pytest.raises(SuiteLoadError):
        load_suite(path)


def test_load_suite_non_mapping(tmp_path: Path) -> None:
    path = tmp_path / "list.yaml"
    path.write_text("- a\n- b\n", encoding="utf-8")
    with pytest.raises(SuiteLoadError):
        load_suite(path)


def test_load_suite_validation_error(tmp_path: Path) -> None:
    path = tmp_path / "invalid.yaml"
    path.write_text(yaml.safe_dump({"name": "x", "version": "1", "cases": []}), encoding="utf-8")
    with pytest.raises(SuiteLoadError):
        load_suite(path)


def test_hashes_are_stable() -> None:
    assert sha256_text("abc") == sha256_text("abc")
    payload = {"name": "n", "version": "1", "cases": [{"id": "a"}]}
    assert dataset_hash(payload) == dataset_hash(payload)
    key_a = cache_key(
        adapter="local",
        model="m",
        prompt_version="p",
        case_id="c",
        user_input="q",
        context=["ctx"],
        seed=0,
    )
    key_b = cache_key(
        adapter="local",
        model="m",
        prompt_version="p",
        case_id="c",
        user_input="q",
        context=["ctx"],
        seed=1,
    )
    assert key_a != key_b
