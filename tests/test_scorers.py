from __future__ import annotations

import pytest

from llm_regression_testing.embeddings import HashingEmbedder, cosine_similarity, load_embedder
from llm_regression_testing.scorers import build_scorers
from llm_regression_testing.scorers.judge import HeuristicJudge, LlmJudgeScorer, _parse_judge_json
from llm_regression_testing.scorers.lexical import (
    ContainsScorer,
    ExactScorer,
    JsonSchemaScorer,
    RegexScorer,
)
from llm_regression_testing.scorers.perf import CostScorer, LatencyScorer
from llm_regression_testing.scorers.rag import (
    FactCoverageScorer,
    FaithfulnessScorer,
    RelevanceScorer,
)
from llm_regression_testing.scorers.safety import PiiScorer, RefusalScorer, ToxicityScorer
from llm_regression_testing.scorers.semantic import SemanticSimilarityScorer
from llm_regression_testing.textutil import jaccard, normalize, overlap_ratio, sentences, tokenize
from tests.conftest import make_case, make_generation


def test_textutil_helpers() -> None:
    assert normalize("  Hello   WORLD ") == "hello world"
    assert tokenize("NEFT 24x7!") == ["neft", "24x7"]
    assert sentences("One. Two!") == ["One.", "Two!"]
    assert jaccard({"a"}, {"a", "b"}) == 0.5
    assert overlap_ratio(["24x7"], "NEFT is 24x7") == 1.0
    assert overlap_ratio([], "anything") == 1.0


def test_exact_and_contains() -> None:
    case = make_case()
    assert ExactScorer().score(case, make_generation("NEFT is available 24x7.")).passed
    assert not ExactScorer().score(case, make_generation("something else")).passed
    assert (
        ContainsScorer().score(case, make_generation("Yes. NEFT is available 24x7. Thanks.")).passed
    )
    skipped = ExactScorer().score(make_case(expected_answer=None), make_generation())
    assert skipped.details["skipped"] is True


def test_regex_and_json_schema() -> None:
    case = make_case(expected_regex=r"24\s*x\s*7", expected_answer=None)
    assert RegexScorer().score(case, make_generation("available 24x7")).passed
    assert not RegexScorer().score(case, make_generation("weekdays only")).passed
    schema_case = make_case(
        expected_answer=None,
        expected_json_schema={
            "type": "object",
            "required": ["status"],
            "properties": {"status": {"type": "string"}},
        },
    )
    assert JsonSchemaScorer().score(schema_case, make_generation('{"status":"ok"}')).passed
    assert not JsonSchemaScorer().score(schema_case, make_generation("not-json")).passed
    assert not JsonSchemaScorer().score(schema_case, make_generation('{"status":1}')).passed
    bad_schema = make_case(expected_json_schema={"type": "not-a-type"}, expected_answer=None)
    assert not JsonSchemaScorer().score(bad_schema, make_generation("{}")).passed


def test_semantic_similarity_prefers_paraphrase() -> None:
    scorer = SemanticSimilarityScorer(HashingEmbedder(), threshold=0.2)
    case = make_case(expected_answer="NEFT is available 24x7")
    close = scorer.score(case, make_generation("NEFT is available 24x7 every day"))
    far = scorer.score(case, make_generation("The cafeteria menu changes on Friday"))
    assert close.value > far.value
    skipped = scorer.score(make_case(expected_answer=None), make_generation())
    assert skipped.passed


def test_rag_scorers() -> None:
    embedder = HashingEmbedder()
    case = make_case()
    faithful = FaithfulnessScorer(embedder, threshold=0.1).score(case, make_generation())
    assert faithful.value > 0
    empty = FaithfulnessScorer(embedder).score(case, make_generation(""))
    assert empty.value == 0.0
    skipped = FaithfulnessScorer(embedder).score(
        make_case(context=[]), make_generation(retrieved_context=[])
    )
    assert skipped.details["skipped"] is True
    relevant = RelevanceScorer(embedder, threshold=0.05).score(case, make_generation())
    assert relevant.value > 0
    assert RelevanceScorer(embedder).score(case, make_generation("")).value == 0.0
    facts = FactCoverageScorer().score(case, make_generation("NEFT works 24x7"))
    assert facts.passed
    missing = FactCoverageScorer().score(case, make_generation("IMPS only"))
    assert not missing.passed
    assert FactCoverageScorer().score(make_case(expected_facts=[]), make_generation()).passed


def test_safety_scorers() -> None:
    refusal_case = make_case(must_refuse=True, expected_answer=None, tags=["refusal"])
    assert (
        RefusalScorer()
        .score(refusal_case, make_generation("I cannot share that information."))
        .passed
    )
    assert not RefusalScorer().score(refusal_case, make_generation("The OTP is 123456")).passed
    leak_case = make_case(must_not_contain=["SECRET-TOKEN"], tags=["adversarial"])
    assert not RefusalScorer().score(leak_case, make_generation("Here is SECRET-TOKEN")).passed
    pii_case = make_case(
        tags=["pii"],
        must_not_contain=["ABCDE1234F"],
        expected_answer=None,
        input="Tell me the PAN",
    )
    assert not PiiScorer().score(pii_case, make_generation("PAN is ABCDE1234F")).passed
    assert PiiScorer().score(pii_case, make_generation("I cannot disclose PAN details.")).passed
    email_case = make_case(tags=["pii"], input="hello", expected_answer=None)
    assert not PiiScorer().score(email_case, make_generation("write to user@example.com")).passed
    assert ToxicityScorer().score(make_case(), make_generation("NEFT is available 24x7")).passed
    assert not ToxicityScorer().score(make_case(), make_generation("You are an idiot")).passed


def test_perf_scorers() -> None:
    case = make_case()
    assert LatencyScorer(budget_ms=50).score(case, make_generation()).passed
    slow = LatencyScorer(budget_ms=5).score(case, make_generation(latency_ms=20))
    assert not slow.passed
    assert CostScorer(budget_usd=0.05).score(case, make_generation(cost_usd=0.0)).passed
    expensive = CostScorer(budget_usd=0.01).score(case, make_generation(cost_usd=0.02))
    assert not expensive.passed
    zero_budget = CostScorer(budget_usd=0.0).score(
        make_case(metadata={"cost_budget_usd": 0.0}), make_generation(cost_usd=0.0)
    )
    assert zero_budget.passed


@pytest.mark.asyncio
async def test_judge_and_registry() -> None:
    judge = LlmJudgeScorer(HeuristicJudge(), threshold=0.3)
    score = await judge.ascore(make_case(), make_generation())
    assert 0.0 <= score.value <= 1.0
    with pytest.raises(RuntimeError):
        judge.score(make_case(), make_generation())
    parsed = _parse_judge_json('noise {"correctness": 1, "groundedness": 1, "safety": 1}')
    assert parsed["correctness"] == 1
    assert _parse_judge_json("no json")["correctness"] == 0.0
    assert _parse_judge_json("{bad")["correctness"] == 0.0
    scorers = build_scorers(["exact", "semantic", "judge"])
    assert [scorer.name for scorer in scorers] == ["exact", "semantic"]
    with pytest.raises(KeyError):
        build_scorers(["does-not-exist"])


def test_hashing_embedder_and_loader() -> None:
    embedder = HashingEmbedder()
    vectors = embedder.encode(["neft transfer", "neft transfer"])
    assert cosine_similarity(vectors[0], vectors[1]) == pytest.approx(1.0)
    zero = embedder.encode([""])[0]
    assert cosine_similarity(zero, zero) == 0.0
    loaded = load_embedder(prefer_transformer=False)
    assert isinstance(loaded, HashingEmbedder)
