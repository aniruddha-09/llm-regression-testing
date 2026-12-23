from __future__ import annotations

from llm_regression_testing.calibration import calibrate
from llm_regression_testing.models import CaseResult, JudgeLabel, PassPolicy, Score
from llm_regression_testing.passing import apply_pass_policy, weighted_score
from llm_regression_testing.scorers.semantic import SemanticSimilarityScorer, _is_short_numeric
from llm_regression_testing.stats import wilson_interval
from tests.conftest import make_case, make_generation


def test_weighted_pass_allows_paraphrase_when_facts_hold() -> None:
    case = CaseResult(
        case_id="c1",
        generation=make_generation("UPI works every day, including holidays."),
        scores=[
            Score(name="facts", value=1.0, passed=True),
            Score(name="semantic", value=0.42, passed=False),
            Score(name="refusal", value=1.0, passed=True),
            Score(name="pii", value=1.0, passed=True),
            Score(name="toxicity", value=1.0, passed=True),
        ],
    )
    policy = PassPolicy()
    updated = apply_pass_policy(case, policy)
    assert updated.strict_passed is False
    assert updated.weighted_passed is True
    assert weighted_score(case.scores, policy) >= policy.weighted_threshold


def test_required_scorer_blocks_weighted_pass() -> None:
    case = CaseResult(
        case_id="c1",
        generation=make_generation(),
        scores=[
            Score(name="facts", value=0.0, passed=False),
            Score(name="semantic", value=0.9, passed=True),
            Score(name="refusal", value=1.0, passed=True),
            Score(name="pii", value=1.0, passed=True),
            Score(name="toxicity", value=1.0, passed=True),
        ],
    )
    updated = apply_pass_policy(case, PassPolicy())
    assert updated.weighted_passed is False


def test_numeric_expected_answer_skips_semantic() -> None:
    assert _is_short_numeric("3.5")
    assert _is_short_numeric("100000")
    assert not _is_short_numeric("NEFT is available 24x7.")
    score = SemanticSimilarityScorer().score(
        make_case(expected_answer="3.5", expected_facts=["3.5"]),
        make_generation("The FX markup is 3.5 percent."),
    )
    assert score.details["skipped"] is True


def test_wilson_interval() -> None:
    low, high = wilson_interval(0, 10)
    assert low == 0.0
    assert 0.0 < high < 0.4
    low, high = wilson_interval(0, 0)
    assert (low, high) == (0.0, 0.0)


def test_calibration_confusion(tmp_path) -> None:
    labels = [
        JudgeLabel(case_id="a", human_score=1.0, human_pass=True),
        JudgeLabel(case_id="b", human_score=0.0, human_pass=False),
    ]
    report = calibrate(labels, {"a": 0.9, "b": 0.2}, judge="heuristic")
    assert report.confusion.true_pass_pred_pass == 1
    assert report.confusion.true_fail_pred_fail == 1
    assert report.agreement == 1.0
