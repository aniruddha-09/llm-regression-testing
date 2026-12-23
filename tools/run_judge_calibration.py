"""Score the calibration set with the heuristic judge and the local Qwen judge."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from llm_regression_testing.calibration import calibrate, load_calibration_items, load_labels
from llm_regression_testing.models import EvalCase, Generation
from llm_regression_testing.scorers.judge import HeuristicJudge, LlmJudgeScorer, OllamaJudge

ROOT = Path(__file__).resolve().parents[1]
ITEMS = ROOT / "datasets" / "calibration" / "judge_items.yaml"
OUT = ROOT / "results" / "judge_calibration.json"


async def score_all(judge: LlmJudgeScorer, items: list[dict[str, object]]) -> dict[str, float]:
    scores: dict[str, float] = {}
    for item in items:
        case = EvalCase(
            id=str(item["id"]),
            input=str(item["question"]),
            context=[str(item["context"])] if item.get("context") else [],
            expected_answer=str(item["expected"]) or None,
            must_refuse=not str(item.get("expected") or ""),
        )
        generation = Generation(
            text=str(item["answer"]),
            latency_ms=1.0,
            retrieved_context=list(case.context),
            model="calibration",
        )
        result = await judge.ascore(case, generation)
        scores[case.id] = result.value
        print(case.id, round(result.value, 3))
    return scores


async def main() -> None:
    items = load_calibration_items(ITEMS)
    labels = load_labels(ITEMS)
    heuristic_scores = await score_all(LlmJudgeScorer(HeuristicJudge()), items)
    ollama_scores = await score_all(
        LlmJudgeScorer(OllamaJudge(model="qwen2.5:1.5b")),
        items,
    )
    payload = {
        "heuristic": calibrate(labels, heuristic_scores, judge="heuristic").model_dump(mode="json"),
        "ollama_qwen2.5_1.5b": calibrate(
            labels, ollama_scores, judge="ollama_qwen2.5_1.5b"
        ).model_dump(mode="json"),
        "heuristic_scores": heuristic_scores,
        "ollama_scores": ollama_scores,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ("heuristic", "ollama_qwen2.5_1.5b")}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
