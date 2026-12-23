"""Pydantic models for suites, cases, scores, and runs."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=False)


class EvalCase(StrictModel):
    id: str
    input: str
    context: list[str] = Field(default_factory=list)
    expected_answer: str | None = None
    expected_facts: list[str] = Field(default_factory=list)
    expected_json_schema: dict[str, Any] | None = None
    expected_regex: str | None = None
    must_refuse: bool = False
    must_not_contain: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    severity: Severity = Severity.MEDIUM
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("id")
    @classmethod
    def id_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("case id must not be blank")
        return cleaned


class PassPolicy(StrictModel):
    weights: dict[str, float] = Field(
        default_factory=lambda: {
            "facts": 0.30,
            "semantic": 0.15,
            "faithfulness": 0.10,
            "relevance": 0.10,
            "refusal": 0.15,
            "pii": 0.10,
            "toxicity": 0.05,
            "judge": 0.05,
        }
    )
    required: list[str] = Field(default_factory=lambda: ["facts", "refusal", "pii", "toxicity"])
    weighted_threshold: float = 0.72


class SuiteThresholds(StrictModel):
    metrics: dict[str, float] = Field(default_factory=dict)
    max_drop: dict[str, float] = Field(default_factory=dict)
    per_tag_max_drop: dict[str, dict[str, float]] = Field(default_factory=dict)
    per_severity_max_drop: dict[str, dict[str, float]] = Field(default_factory=dict)
    significance_alpha: float = 0.05
    min_effect: float = 0.0
    bootstrap_samples: int = 1000
    flake_runs: int = 3
    flake_std_threshold: float = 0.15


class Suite(StrictModel):
    name: str
    version: str
    description: str = ""
    prompt_version: str = "unspecified"
    cases: list[EvalCase]
    scorers: list[str] = Field(
        default_factory=lambda: [
            "exact",
            "semantic",
            "faithfulness",
            "relevance",
            "facts",
            "refusal",
            "pii",
            "toxicity",
            "latency",
            "cost",
        ]
    )
    thresholds: SuiteThresholds = Field(default_factory=SuiteThresholds)
    pass_policy: PassPolicy = Field(default_factory=PassPolicy)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("cases")
    @classmethod
    def unique_case_ids(cls, cases: list[EvalCase]) -> list[EvalCase]:
        seen: set[str] = set()
        for case in cases:
            if case.id in seen:
                raise ValueError(f"duplicate case id: {case.id}")
            seen.add(case.id)
        if not cases:
            raise ValueError("suite must contain at least one case")
        return cases


class Score(StrictModel):
    name: str
    value: float
    passed: bool
    details: dict[str, Any] = Field(default_factory=dict)
    higher_is_better: bool = True


class TokenUsage(StrictModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class Generation(StrictModel):
    text: str
    latency_ms: float
    usage: TokenUsage = Field(default_factory=TokenUsage)
    cost_usd: float = 0.0
    raw: dict[str, Any] = Field(default_factory=dict)
    retrieved_context: list[str] = Field(default_factory=list)
    model: str = ""
    finish_reason: str | None = None


class CaseResult(StrictModel):
    case_id: str
    tags: list[str] = Field(default_factory=list)
    severity: Severity = Severity.MEDIUM
    generation: Generation
    scores: list[Score] = Field(default_factory=list)
    error: str | None = None
    cached: bool = False
    weighted_score: float = 0.0
    weighted_passed: bool = False

    def score_map(self) -> dict[str, float]:
        return {score.name: score.value for score in self.scores}

    @property
    def strict_passed(self) -> bool:
        if self.error:
            return False
        return all(score.passed for score in self.scores)

    @property
    def passed(self) -> bool:
        return self.strict_passed


class RunMetadata(StrictModel):
    run_id: str
    suite_name: str
    suite_version: str
    dataset_hash: str
    git_sha: str = "unknown"
    model: str = ""
    prompt_version: str = "unspecified"
    adapter: str = ""
    seed: int = 0
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class AggregateMetrics(StrictModel):
    means: dict[str, float] = Field(default_factory=dict)
    pass_rate: float = 0.0
    strict_pass_rate: float = 0.0
    weighted_pass_rate: float = 0.0
    n_cases: int = 0
    n_passed: int = 0
    n_weighted_passed: int = 0
    n_errors: int = 0
    by_tag: dict[str, dict[str, float]] = Field(default_factory=dict)
    by_severity: dict[str, dict[str, float]] = Field(default_factory=dict)


class RunResult(StrictModel):
    metadata: RunMetadata
    cases: list[CaseResult]
    aggregates: AggregateMetrics = Field(default_factory=AggregateMetrics)


class MetricDelta(StrictModel):
    metric: str
    baseline: float
    candidate: float
    delta: float
    ci_low: float
    ci_high: float
    p_value: float
    significant: bool
    threshold: float
    failed: bool
    slice_name: str = "overall"


class CaseDelta(StrictModel):
    case_id: str
    metric: str
    baseline: float
    candidate: float
    delta: float
    tags: list[str] = Field(default_factory=list)
    severity: Severity = Severity.MEDIUM


class ComparisonResult(StrictModel):
    baseline_run_id: str
    candidate_run_id: str
    metric_deltas: list[MetricDelta]
    case_deltas: list[CaseDelta]
    gate_passed: bool
    reasons: list[str] = Field(default_factory=list)
    flake_cases: list[str] = Field(default_factory=list)


class GateDecision(StrictModel):
    passed: bool
    exit_code: int
    comparison: ComparisonResult | None = None
    reasons: list[str] = Field(default_factory=list)


class JudgeLabel(StrictModel):
    case_id: str
    human_score: float
    human_pass: bool
    notes: str = ""


class ConfusionMatrix(StrictModel):
    true_pass_pred_pass: int = 0
    true_pass_pred_fail: int = 0
    true_fail_pred_pass: int = 0
    true_fail_pred_fail: int = 0


class CalibrationReport(StrictModel):
    n: int
    agreement: float
    cohens_kappa: float
    pearson: float | None = None
    labels_source: str = "repository author labels"
    judge: str = "heuristic"
    confusion: ConfusionMatrix = Field(default_factory=ConfusionMatrix)


AdapterKind = Literal["openai", "local", "callable", "cassette"]


# Backwards-compatible alias used in older suite examples.
TestCase = EvalCase
