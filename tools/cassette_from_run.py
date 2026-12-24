"""Build a replay cassette from a stored run so CI can score the same generations."""

from __future__ import annotations

import json
from pathlib import Path

from llm_regression_testing.hashing import cache_key
from llm_regression_testing.models import RunResult
from llm_regression_testing.suite import load_suite

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    suite = load_suite(ROOT / "datasets" / "banking_rag_v1.yaml")
    run = RunResult.model_validate_json(
        (ROOT / "results" / "baseline.json").read_text(encoding="utf-8")
    )
    by_id = {case.case_id: case for case in run.cases}
    store: dict[str, object] = {}
    for case in suite.cases:
        result = by_id[case.id]
        key = cache_key(
            adapter="cassette",
            model=run.metadata.model,
            prompt_version=suite.prompt_version,
            case_id=case.id,
            user_input=case.input,
            context=list(case.context),
            seed=run.metadata.seed,
        )
        store[key] = result.generation.model_dump(mode="json")
    out = ROOT / "cassettes" / "banking_rag_baseline.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(store, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(store)} cassette entries to {out}")


if __name__ == "__main__":
    main()
