from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from llm_regression_testing.calibration import calibrate, load_labels
from llm_regression_testing.cli import EXIT_GATE_FAILED, EXIT_OK, main
from llm_regression_testing.gitinfo import git_branch, git_sha
from llm_regression_testing.models import JudgeLabel
from llm_regression_testing.reports import (
    render_markdown_summary,
    write_html_report,
    write_json_report,
    write_junit_report,
    write_markdown_report,
)
from llm_regression_testing.storage import (
    SqliteStore,
    export_history_index,
    export_run_json,
    load_run_json,
    open_store,
)
from llm_regression_testing.suite import dump_suite
from tests.conftest import make_suite
from tests.test_runner_and_baseline import _run_with_scores


def test_sqlite_history(tmp_path: Path) -> None:
    store = SqliteStore(tmp_path / "history.sqlite")
    run = _run_with_scores("run-1", {"c1": 0.9})
    store.save_run(run)
    loaded = store.get_run("run-1")
    assert loaded is not None
    assert loaded.metadata.run_id == "run-1"
    assert store.get_run("missing") is None
    latest = store.latest_run("demo")
    assert latest is not None
    rows = store.list_runs("demo")
    assert rows[0]["run_id"] == "run-1"
    export_history_index(store, tmp_path / "index.json", "demo")
    opened = open_store(str(tmp_path / "other.sqlite"))
    opened.save_run(run)
    export_run_json(run, tmp_path / "run.json")
    assert load_run_json(tmp_path / "run.json").metadata.run_id == "run-1"


def test_reports(tmp_path: Path) -> None:
    run = _run_with_scores("run-1", {"c1": 0.2, "c2": 0.9})
    write_json_report(tmp_path / "report.json", run)
    write_junit_report(tmp_path / "report.xml", run)
    write_markdown_report(tmp_path / "report.md", run)
    write_html_report(tmp_path / "report.html", run)
    xml = (tmp_path / "report.xml").read_text(encoding="utf-8")
    assert "testsuite" in xml
    html = (tmp_path / "report.html").read_text(encoding="utf-8")
    assert "Pass rate" in html
    summary = render_markdown_summary(run)
    assert "llm-regression-testing" in summary


def test_cli_compare_gate_report(tmp_path: Path) -> None:
    baseline = _run_with_scores("b", {f"c{i}": 0.9 for i in range(10)})
    candidate = _run_with_scores("c", {f"c{i}": 0.3 for i in range(10)})
    export_run_json(baseline, tmp_path / "baseline.json")
    export_run_json(candidate, tmp_path / "candidate.json")
    suite = make_suite()
    dump_suite(suite, tmp_path / "suite.yaml")
    assert (
        main(
            [
                "compare",
                "--baseline",
                str(tmp_path / "baseline.json"),
                "--candidate",
                str(tmp_path / "candidate.json"),
                "--suite",
                str(tmp_path / "suite.yaml"),
                "--out",
                str(tmp_path / "cmp.json"),
            ]
        )
        == EXIT_OK
    )
    code = main(
        [
            "gate",
            "--baseline",
            str(tmp_path / "baseline.json"),
            "--candidate",
            str(tmp_path / "candidate.json"),
            "--suite",
            str(tmp_path / "suite.yaml"),
            "--markdown-out",
            str(tmp_path / "gate.md"),
        ]
    )
    assert code == EXIT_GATE_FAILED
    assert (
        main(
            [
                "report",
                "--run",
                str(tmp_path / "candidate.json"),
                "--html-out",
                str(tmp_path / "out.html"),
                "--junit-out",
                str(tmp_path / "out.xml"),
                "--markdown-out",
                str(tmp_path / "out.md"),
                "--json-out",
                str(tmp_path / "out.json"),
            ]
        )
        == EXIT_OK
    )
    assert main(["report", "--run", str(tmp_path / "candidate.json")]) == EXIT_OK
    assert main([]) == 2


def test_cli_run_with_cassette(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    suite = make_suite()
    dump_suite(suite, tmp_path / "suite.yaml")
    cassette = tmp_path / "cassette.json"
    # Replay without a cassette file should fail at runtime.
    code = main(
        [
            "run",
            "--suite",
            str(tmp_path / "suite.yaml"),
            "--adapter",
            "cassette",
            "--cassette",
            str(cassette),
            "--out",
            str(tmp_path / "run.json"),
            "--store",
            str(tmp_path / "db.sqlite"),
            "--cache-dir",
            str(tmp_path / "cache"),
        ]
    )
    assert code == 3


def test_calibration(tmp_path: Path) -> None:
    labels_path = tmp_path / "labels.yaml"
    labels_path.write_text(
        yaml.safe_dump(
            {
                "labels": [
                    {"case_id": "a", "human_score": 0.9, "human_pass": True},
                    {"case_id": "b", "human_score": 0.2, "human_pass": False},
                    {"case_id": "c", "human_score": 0.8, "human_pass": True},
                ]
            }
        ),
        encoding="utf-8",
    )
    labels = load_labels(labels_path)
    report = calibrate(labels, {"a": 0.85, "b": 0.1, "c": 0.7})
    assert report.n == 3
    assert report.agreement == 1.0
    run = _run_with_scores("r", {"a": 0.9})
    # attach judge scores
    from llm_regression_testing.models import Score

    run.cases[0].scores.append(Score(name="judge", value=0.9, passed=True))
    run.cases[0].case_id = "a"
    export_run_json(run, tmp_path / "run.json")
    labels_path.write_text(
        yaml.safe_dump({"labels": [{"case_id": "a", "human_score": 1.0, "human_pass": True}]}),
        encoding="utf-8",
    )
    assert (
        main(["calibrate", "--labels", str(labels_path), "--run", str(tmp_path / "run.json")]) == 0
    )
    with pytest.raises(ValueError):
        load_labels(tmp_path / "missing.yaml") if False else calibrate([], {})
    with pytest.raises(ValueError):
        calibrate([JudgeLabel(case_id="z", human_score=1.0, human_pass=True)], {})


def test_gitinfo_does_not_crash() -> None:
    assert isinstance(git_sha(), str)
    assert isinstance(git_branch(), str)
