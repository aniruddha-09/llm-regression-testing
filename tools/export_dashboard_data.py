"""Export committed run JSON into the dashboard public data directory."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUT = ROOT / "dashboard" / "public" / "data"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    runs = []
    for path in sorted(RESULTS.glob("*.json")):
        if path.name.startswith("compare_") or path.name == "summary.json":
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        if "metadata" not in payload:
            continue
        target = OUT / path.name
        shutil.copyfile(path, target)
        runs.append(
            {
                "file": path.name,
                "run_id": payload["metadata"]["run_id"],
                "variant": payload["metadata"].get("extra", {}).get("variant", path.stem),
                "model": payload["metadata"]["model"],
                "git_sha": payload["metadata"]["git_sha"],
                "pass_rate": payload["aggregates"]["pass_rate"],
                "weighted_pass_rate": payload["aggregates"].get("weighted_pass_rate", payload["aggregates"]["pass_rate"]),
                "means": payload["aggregates"]["means"],
                "started_at": payload["metadata"]["started_at"],
            }
        )
    (OUT / "index.json").write_text(json.dumps({"runs": runs}, indent=2) + "\n", encoding="utf-8")
    summary = RESULTS / "summary.json"
    if summary.exists():
        shutil.copyfile(summary, OUT / "summary.json")
    for path in RESULTS.glob("compare_*.json"):
        shutil.copyfile(path, OUT / path.name)
    print(f"exported {len(runs)} runs to {OUT}")


if __name__ == "__main__":
    main()
