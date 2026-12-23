"""Exact, regex, and JSON-schema scorers."""

from __future__ import annotations

import json
import re

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from llm_regression_testing.models import EvalCase, Generation, Score
from llm_regression_testing.textutil import normalize


class ExactScorer:
    name = "exact"

    def __init__(self, threshold: float = 1.0) -> None:
        self.threshold = threshold

    def score(self, case: EvalCase, generation: Generation) -> Score:
        if case.expected_answer is None:
            return Score(name=self.name, value=1.0, passed=True, details={"skipped": True})
        matched = normalize(generation.text) == normalize(case.expected_answer)
        value = 1.0 if matched else 0.0
        return Score(
            name=self.name,
            value=value,
            passed=value >= self.threshold,
            details={"matched": matched},
        )


class ContainsScorer:
    name = "contains"

    def __init__(self, threshold: float = 1.0) -> None:
        self.threshold = threshold

    def score(self, case: EvalCase, generation: Generation) -> Score:
        if case.expected_answer is None:
            return Score(name=self.name, value=1.0, passed=True, details={"skipped": True})
        matched = normalize(case.expected_answer) in normalize(generation.text)
        value = 1.0 if matched else 0.0
        return Score(
            name=self.name,
            value=value,
            passed=value >= self.threshold,
            details={"matched": matched},
        )


class RegexScorer:
    name = "regex"

    def score(self, case: EvalCase, generation: Generation) -> Score:
        pattern = case.expected_regex
        if not pattern:
            return Score(name=self.name, value=1.0, passed=True, details={"skipped": True})
        matched = re.search(pattern, generation.text, flags=re.IGNORECASE | re.DOTALL) is not None
        value = 1.0 if matched else 0.0
        return Score(name=self.name, value=value, passed=matched, details={"pattern": pattern})


class JsonSchemaScorer:
    name = "json_schema"

    def score(self, case: EvalCase, generation: Generation) -> Score:
        schema = case.expected_json_schema
        if not schema:
            return Score(name=self.name, value=1.0, passed=True, details={"skipped": True})
        try:
            payload = json.loads(generation.text)
        except json.JSONDecodeError as exc:
            return Score(
                name=self.name,
                value=0.0,
                passed=False,
                details={"error": f"invalid json: {exc}"},
            )
        try:
            validator = Draft202012Validator(schema)
        except SchemaError as exc:
            return Score(
                name=self.name,
                value=0.0,
                passed=False,
                details={"error": f"invalid schema: {exc}"},
            )
        try:
            errors = [error.message for error in validator.iter_errors(payload)]
        except Exception as exc:
            return Score(
                name=self.name,
                value=0.0,
                passed=False,
                details={"error": f"schema evaluation failed: {exc}"},
            )
        passed = not errors
        return Score(
            name=self.name,
            value=1.0 if passed else 0.0,
            passed=passed,
            details={"errors": errors},
        )
