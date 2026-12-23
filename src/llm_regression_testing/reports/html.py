"""Self-contained HTML report."""

from __future__ import annotations

from html import escape
from pathlib import Path

from llm_regression_testing.models import ComparisonResult, RunResult

CSS = """
:root { --bg:#0f1419; --card:#1a222c; --text:#e8eef4; --muted:#93a1b0; --ok:#3dd68c; --bad:#ff6b6b; --line:#2a3542; --accent:#6cb6ff; }
body { margin:0; font-family: ui-sans-serif, system-ui, sans-serif; background:var(--bg); color:var(--text); }
main { max-width: 1100px; margin: 0 auto; padding: 32px 20px 64px; }
h1,h2 { font-weight: 650; }
.muted { color: var(--muted); }
.grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap:12px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px; }
.ok { color: var(--ok); } .bad { color: var(--bad); }
table { width:100%; border-collapse: collapse; font-size: 14px; }
th, td { border-bottom:1px solid var(--line); padding:8px 6px; text-align:left; vertical-align: top; }
th { color: var(--muted); font-weight: 600; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; }
.answer { white-space: pre-wrap; color: var(--muted); }
"""


def write_html_report(
    path: str | Path,
    run: RunResult,
    comparison: ComparisonResult | None = None,
) -> None:
    cards = [
        ("Pass rate", f"{run.aggregates.pass_rate:.1%}"),
        ("Cases", str(run.aggregates.n_cases)),
        ("Errors", str(run.aggregates.n_errors)),
        ("Model", run.metadata.model or "n/a"),
    ]
    metric_rows = "".join(
        f"<tr><td>{escape(name)}</td><td>{value:.3f}</td></tr>"
        for name, value in sorted(run.aggregates.means.items())
    )
    comparison_html = ""
    if comparison is not None:
        status = "passed" if comparison.gate_passed else "failed"
        klass = "ok" if comparison.gate_passed else "bad"
        rows = "".join(
            "<tr>"
            f"<td>{escape(delta.slice_name)}</td>"
            f"<td>{escape(delta.metric)}</td>"
            f"<td>{delta.baseline:.3f}</td>"
            f"<td>{delta.candidate:.3f}</td>"
            f"<td>{delta.delta:+.3f}</td>"
            f"<td>{delta.p_value:.4f}</td>"
            f"<td>{'yes' if delta.failed else 'no'}</td>"
            "</tr>"
            for delta in comparison.metric_deltas
            if delta.slice_name == "overall" or delta.failed
        )
        reasons = "".join(f"<li>{escape(reason)}</li>" for reason in comparison.reasons)
        comparison_html = f"""
        <h2>Baseline comparison</h2>
        <p class="{klass}">Gate {status}</p>
        <table><thead><tr><th>Slice</th><th>Metric</th><th>Baseline</th><th>Candidate</th>
        <th>Delta</th><th>p</th><th>Failed</th></tr></thead><tbody>{rows}</tbody></table>
        <ul>{reasons}</ul>
        """
    case_rows = []
    for case in run.cases:
        status = "pass" if case.passed else "fail"
        klass = "ok" if case.passed else "bad"
        scores = ", ".join(f"{score.name}={score.value:.2f}" for score in case.scores)
        case_rows.append(
            "<tr>"
            f"<td><code>{escape(case.case_id)}</code></td>"
            f"<td class='{klass}'>{status}</td>"
            f"<td>{escape(', '.join(case.tags))}</td>"
            f"<td>{escape(scores)}</td>"
            f"<td class='answer'>{escape(case.generation.text[:500])}</td>"
            "</tr>"
        )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape(run.metadata.suite_name)} report</title>
  <style>{CSS}</style>
</head>
<body>
<main>
  <h1>{escape(run.metadata.suite_name)}</h1>
  <p class="muted">Run {escape(run.metadata.run_id)} · git {escape(run.metadata.git_sha[:12])} ·
  dataset {escape(run.metadata.dataset_hash[:12])} · prompt {escape(run.metadata.prompt_version)}</p>
  <div class="grid">
    {"".join(f'<div class="card"><div class="muted">{escape(label)}</div><div>{escape(value)}</div></div>' for label, value in cards)}
  </div>
  <h2>Metrics</h2>
  <table><thead><tr><th>Metric</th><th>Mean</th></tr></thead><tbody>{metric_rows}</tbody></table>
  {comparison_html}
  <h2>Cases</h2>
  <table>
    <thead><tr><th>Case</th><th>Status</th><th>Tags</th><th>Scores</th><th>Output</th></tr></thead>
    <tbody>{"".join(case_rows)}</tbody>
  </table>
</main>
</body>
</html>
"""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")
