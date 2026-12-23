"""Command-line interface: run, compare, gate, report, record."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from llm_regression_testing.adapters.cassette import CassetteAdapter
from llm_regression_testing.adapters.local import LocalModelAdapter
from llm_regression_testing.adapters.openai_compat import OpenAICompatAdapter
from llm_regression_testing.baseline import compare_runs, detect_flaky_cases
from llm_regression_testing.calibration import calibrate, load_labels
from llm_regression_testing.embeddings import load_embedder
from llm_regression_testing.models import ComparisonResult
from llm_regression_testing.reports import (
    render_markdown_summary,
    write_html_report,
    write_json_report,
    write_junit_report,
    write_markdown_report,
)
from llm_regression_testing.runner import Runner
from llm_regression_testing.scorers import LlmJudgeScorer, build_scorers
from llm_regression_testing.storage import export_run_json, load_run_json, open_store
from llm_regression_testing.suite import load_suite

EXIT_OK = 0
EXIT_GATE_FAILED = 1
EXIT_USAGE = 2
EXIT_RUNTIME = 3


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            return asyncio.run(_cmd_run(args))
        if args.command == "record":
            args.record = True
            return asyncio.run(_cmd_run(args))
        if args.command == "compare":
            return _cmd_compare(args)
        if args.command == "gate":
            return _cmd_gate(args)
        if args.command == "report":
            return _cmd_report(args)
        if args.command == "calibrate":
            return _cmd_calibrate(args)
        parser.print_help()
        return EXIT_USAGE
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_RUNTIME


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="llmrt", description="LLM regression testing")
    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="Execute a suite against a target")
    _add_run_flags(run)

    record = sub.add_parser("record", help="Record cassette responses while running")
    _add_run_flags(record)

    compare = sub.add_parser("compare", help="Compare two run JSON files")
    compare.add_argument("--baseline", required=True)
    compare.add_argument("--candidate", required=True)
    compare.add_argument("--suite", default=None)
    compare.add_argument("--out", default=None)

    gate = sub.add_parser("gate", help="Compare and exit non-zero on significant regression")
    gate.add_argument("--baseline", required=True)
    gate.add_argument("--candidate", required=True)
    gate.add_argument("--suite", default=None)
    gate.add_argument("--markdown-out", default=None)

    report = sub.add_parser("report", help="Render reports from a run JSON file")
    report.add_argument("--run", required=True)
    report.add_argument("--comparison", default=None)
    report.add_argument("--json-out", default=None)
    report.add_argument("--junit-out", default=None)
    report.add_argument("--markdown-out", default=None)
    report.add_argument("--html-out", default=None)

    calibrate_p = sub.add_parser("calibrate", help="Measure judge agreement on labelled data")
    calibrate_p.add_argument("--labels", required=True)
    calibrate_p.add_argument("--run", required=True)
    calibrate_p.add_argument("--out", default=None)
    return parser


def _add_run_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--suite", required=True)
    parser.add_argument("--adapter", choices=["openai", "local", "cassette"], default="local")
    parser.add_argument("--model", default=os.environ.get("LLMRT_MODEL", "qwen2.5:0.5b"))
    parser.add_argument(
        "--base-url", default=os.environ.get("LLMRT_BASE_URL", "http://127.0.0.1:11434/v1")
    )
    parser.add_argument("--cassette", default=None)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--rate", type=float, default=None)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--cache-dir", default=".llmrt/cache")
    parser.add_argument("--store", default=".llmrt/history.sqlite")
    parser.add_argument("--out", default=".llmrt/last_run.json")
    parser.add_argument("--html-out", default=None)
    parser.add_argument("--junit-out", default=None)
    parser.add_argument("--markdown-out", default=None)
    parser.add_argument(
        "--hash-embeddings",
        action="store_true",
        help="Use the hashing embedder instead of the local sentence encoder",
    )
    parser.add_argument(
        "--judge",
        choices=["heuristic", "ollama"],
        default="heuristic",
        help="Judge backend. ollama uses the local Qwen model.",
    )
    parser.add_argument("--record", action="store_true")
    parser.set_defaults(record=False)


def _make_adapter(
    args: argparse.Namespace,
) -> OpenAICompatAdapter | LocalModelAdapter | CassetteAdapter:
    api_key = os.environ.get("LLMRT_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if args.adapter == "openai":
        inner: OpenAICompatAdapter | LocalModelAdapter = OpenAICompatAdapter(
            base_url=args.base_url,
            model=args.model,
            api_key=api_key,
        )
    else:
        inner = LocalModelAdapter(base_url=args.base_url, model=args.model)
    if args.adapter == "cassette" or args.cassette:
        if not args.cassette:
            raise ValueError("--cassette path is required for cassette adapter")
        mode = "record" if args.record or args.command == "record" else "replay"
        prompt_version = getattr(args, "prompt_version", "unspecified")
        if mode == "replay":
            return CassetteAdapter(
                args.cassette, mode="replay", model=args.model, prompt_version=prompt_version
            )
        return CassetteAdapter(
            args.cassette,
            inner=inner,
            mode=mode,
            model=args.model,
            prompt_version=prompt_version,
        )
    return inner


async def _cmd_run(args: argparse.Namespace) -> int:
    suite = load_suite(args.suite)
    args.prompt_version = suite.prompt_version
    adapter = _make_adapter(args)
    embedder = load_embedder(prefer_transformer=not bool(args.hash_embeddings))
    scorers = build_scorers(suite.scorers, embedder=embedder)
    judge = None
    if "judge" in suite.scorers:
        if args.judge == "ollama":
            from llm_regression_testing.scorers.judge import OllamaJudge

            judge = LlmJudgeScorer(OllamaJudge(model=args.model, base_url=args.base_url))
        else:
            judge = LlmJudgeScorer()
    runner = Runner(
        adapter,
        scorers=scorers,
        judge=judge,
        concurrency=args.concurrency,
        retries=args.retries,
        rate_per_sec=args.rate,
        cache_dir=args.cache_dir,
        seed=args.seed,
    )
    try:
        result = await runner.run(suite)
    finally:
        await adapter.aclose()
    store = open_store(args.store)
    store.save_run(result)
    export_run_json(result, args.out)
    if args.html_out:
        write_html_report(args.html_out, result)
    if args.junit_out:
        write_junit_report(args.junit_out, result)
    if args.markdown_out:
        write_markdown_report(args.markdown_out, result)
    print(render_markdown_summary(result))
    if result.aggregates.n_errors:
        return EXIT_RUNTIME
    return EXIT_OK


def _load_thresholds(suite_path: str | None) -> object:
    if not suite_path:
        return None
    return load_suite(suite_path).thresholds


def _cmd_compare(args: argparse.Namespace) -> int:
    baseline = load_run_json(args.baseline)
    candidate = load_run_json(args.candidate)
    thresholds = load_suite(args.suite).thresholds if args.suite else None
    comparison = compare_runs(baseline, candidate, thresholds)
    payload = comparison.model_dump(mode="json")
    text = json.dumps(payload, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return EXIT_OK


def _cmd_gate(args: argparse.Namespace) -> int:
    baseline = load_run_json(args.baseline)
    candidate = load_run_json(args.candidate)
    thresholds = load_suite(args.suite).thresholds if args.suite else None
    comparison = compare_runs(baseline, candidate, thresholds)
    summary = render_markdown_summary(candidate, comparison)
    if args.markdown_out:
        Path(args.markdown_out).write_text(summary, encoding="utf-8")
    print(summary)
    return EXIT_OK if comparison.gate_passed else EXIT_GATE_FAILED


def _cmd_report(args: argparse.Namespace) -> int:
    run = load_run_json(args.run)
    comparison = None
    if args.comparison:
        comparison = ComparisonResult.model_validate_json(
            Path(args.comparison).read_text(encoding="utf-8")
        )
    if args.json_out:
        write_json_report(args.json_out, run, comparison)
    if args.junit_out:
        write_junit_report(args.junit_out, run)
    if args.markdown_out:
        write_markdown_report(args.markdown_out, run, comparison)
    if args.html_out:
        write_html_report(args.html_out, run, comparison)
    if not any([args.json_out, args.junit_out, args.markdown_out, args.html_out]):
        print(render_markdown_summary(run, comparison))
    return EXIT_OK


def _cmd_calibrate(args: argparse.Namespace) -> int:
    labels = load_labels(args.labels)
    run = load_run_json(args.run)
    judge_scores = {
        case.case_id: case.score_map()["judge"] for case in run.cases if "judge" in case.score_map()
    }
    report = calibrate(labels, judge_scores)
    text = report.model_dump_json(indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return EXIT_OK


def detect_flakes_from_paths(paths: list[str], std_threshold: float = 0.15) -> list[str]:
    runs = [load_run_json(path) for path in paths]
    return detect_flaky_cases(runs, std_threshold=std_threshold)


if __name__ == "__main__":
    raise SystemExit(main())
