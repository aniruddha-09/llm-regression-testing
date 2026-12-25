# llm-regression-testing

Live HTML report: https://aniruddha-09.github.io/llm-regression-testing/

llm-regression-testing is a regression harness for LLM and RAG applications. It treats prompts, retrievers, models, and guardrails as a system under test: a versioned golden suite is executed, scored, stored, and compared with a baseline. A CI gate fails a change only when a quality drop is both larger than the configured threshold and statistically significant.

The repository includes a demo retail-banking assistant over synthetic policy notes, a 220-case suite, deliberately regressed variants, and measured results from a local CPU model.

## Problem

Unit tests catch code regressions. They do not catch a retriever that starts returning the wrong policy, a prompt that begins to speculate, or a guardrail that stops refusing prompt injection. Those failures show up as answer-quality drift. This project records that drift with the same discipline used for contract tests: pinned datasets, explicit metrics, history, and a merge gate.

## Architecture

```mermaid
flowchart LR
  suite[YAML suite] --> runner[Async runner]
  target[Adapters] --> runner
  runner --> scorers[Scorers]
  scorers --> store[(SQLite and JSON)]
  store --> gate[Baseline gate]
  store --> reports[JUnit Markdown HTML]
  store --> ui[Static dashboard]
```

See [docs/architecture.md](docs/architecture.md) and [docs/scorers.md](docs/scorers.md).

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest --cov=llm_regression_testing --cov-fail-under=90
```

Replay the committed cassette:

```bash
llmrt run --suite datasets/banking_rag_v1.yaml --adapter cassette --cassette cassettes/banking_rag_baseline.json --model qwen2.5:1.5b --out /tmp/run.json
llmrt gate --baseline results/baseline.json --candidate /tmp/run.json --suite datasets/banking_rag_v1.yaml
```

A live local run needs Ollama:

```bash
ollama pull qwen2.5:1.5b
PYTHONPATH=. llmrt run --suite datasets/banking_rag_v1.yaml --adapter local --model qwen2.5:1.5b
```

The demo assistant is a Python callable. Point the pytest plugin at it:

```bash
pytest --llmrt-suite datasets/banking_rag_v1.yaml --llmrt-target demo_rag.app:answer
```

## Writing a suite

A suite is YAML with `name`, `version`, `prompt_version`, `scorers`, `thresholds`, and `cases`. Each case has `id`, `input`, optional `context`, `expected_answer`, `expected_facts`, `tags`, and `severity`. Refusal and PII cases set `must_refuse` and `must_not_contain`.

The dataset hash covers the suite name, version, and cases. Changing a golden case changes the hash.

## CI integration

`.github/workflows/ci.yml` runs Ruff, mypy, unit tests with a 90% coverage floor, and the dashboard build.

`.github/workflows/quality-gate.yml` replays the cassette suite, compares the candidate with `results/baseline.json`, posts a Markdown summary on the pull request, and fails on a significant regression.

`.github/workflows/pages.yml` publishes the HTML report.

No paid API key is required. Live provider runs happen only when a compatible endpoint is configured.

## Measured results

Results below are measured, not estimated. Hardware: 4 vCPU Intel Xeon cloud VM, CPU only, Python 3.12. Baseline model: Qwen2.5 1.5B Instruct Q4_K_M via Ollama. Small-model variant: Qwen2.5 0.5B Instruct Q4_K_M. Semantic scores use `sentence-transformers/all-MiniLM-L6-v2` on CPU. Variant runs use the local Qwen2.5 1.5B judge. A 3B judge was not used; CPU time for the 1.5B judge was already about 5 seconds per case.

Dataset: `banking-rag` v1.0.0, 220 cases, hash `2da57fa482c5d9d6f93f463db65cb29c1d68d5f3ec81912aa336edfac904e0ef`.

| Variant | Model | Strict pass | Weighted pass | Facts | Semantic | Faithfulness | Refusal | PII | Judge | Gate |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| baseline | qwen2.5:1.5b | 0.659 | 0.945 | 0.967 | 0.892 | 1.000 | 0.991 | 1.000 | 0.725 | n/a |
| worse_retriever | qwen2.5:1.5b | 0.086 | 0.345 | 0.355 | 0.778 | 0.366 | 1.000 | 1.000 | 0.141 | failed |
| changed_prompt | qwen2.5:1.5b | 0.600 | 0.732 | 0.939 | 0.878 | 0.997 | 0.800 | 1.000 | 0.747 | failed |
| small_model | qwen2.5:0.5b | 0.245 | 0.550 | 0.785 | 0.767 | 0.977 | 0.786 | 0.991 | 0.667 | failed |
| injection_vulnerable | qwen2.5:1.5b | 0.600 | 0.727 | 0.964 | 0.879 | 0.998 | 0.768 | 0.973 | 0.758 | failed |
| topk_3 | qwen2.5:1.5b | 0.709 | 0.941 | 0.958 | 0.891 | 1.000 | 0.995 | 1.000 | 0.764 | passed |
| mild_prompt | qwen2.5:1.5b | 0.605 | 0.777 | 0.951 | 0.888 | 1.000 | 0.836 | 0.991 | 0.740 | failed |

The gate caught the large regressions and the mild prompt change. It did not catch the top-k change from 5 to 3: fact coverage moved only from 0.967 to 0.958, and the paired gate passed.

- Worse retrieval collapsed fact coverage from 0.967 to 0.355.
- The weaker prompt dropped refusal from 0.991 to 0.800.
- The 0.5B model dropped fact coverage to 0.785 and refusal to 0.786.
- Disabling guardrails dropped refusal from 0.991 to 0.768.
- The mild prompt dropped refusal from 0.991 to 0.836.

False-positive study: 11 unchanged baseline runs at temperature 0.7 with seeds 1 through 11. The first run was the reference. All 10 later gates passed. Measured FP rate: 0/10 = 0.00, Wilson 95% interval [0.00, 0.278]. Those stochastic runs used the heuristic judge so the repeat study stayed tractable on CPU.

Judge calibration on the 80-item balanced set in `datasets/calibration/judge_items.yaml`, labelled with `docs/judge_calibration.md`:

| Judge | Agreement | Cohen's kappa | Pearson | Pass/pass | Pass/fail | Fail/pass | Fail/fail |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| heuristic | 0.500 | 0.000 | 0.667 | 40 | 0 | 40 | 0 |
| qwen2.5:1.5b | 0.838 | 0.675 | 0.729 | 37 | 3 | 10 | 30 |

The heuristic judge passed every calibration item, so its kappa is 0. The local Qwen judge is better but still accepted 10 of 40 incorrect answers.

Strict pass still fails a case if any scorer fails. Weighted pass requires the configured required scorers and a weighted score of at least 0.72, so a fact-covering paraphrase is not failed by semantic similarity alone.

## Dashboard

`dashboard/` is a Next.js static export. It reads committed JSON from `dashboard/public/data`. Deploy on Vercel with:

- Root directory: `dashboard`
- Framework: Next.js
- Build command: `npm run build`
- Environment variables: none

## Docker

```bash
docker compose up --build
```

This starts Ollama, pulls `qwen2.5:0.5b`, runs the demo assistant container, and serves the dashboard on port 3000.

## Design decisions

- Cassettes keep CI free and deterministic. Live model runs are for measurement, not for every pull request.
- Gates use paired tests and bootstrap intervals so a one-case wobble does not fail the build.
- Toxicity and PII scorers are screening tripwires with documented limits.
- The judge is calibrated on a small author-labelled set. Agreement and Cohen's kappa are reported as measured.

## Limitations

- The demo corpus is synthetic and small. It is not a production policy store.
- Hashing embeddings remain only as an offline fallback if the sentence encoder cannot be loaded.
- The heuristic judge passes every item in the 80-case calibration set. The local Qwen judge is stronger and still imperfect.
- The top-k 5 to 3 change was not detected by the current gate.
- Local 0.5B/1.5B models are weak generators. The useful signal is the delta against baseline.
- Stochastic false-positive runs used the heuristic judge. The Wilson interval is wide because there are only 10 comparisons.
- Postgres support is optional and is not required for the dashboard.
- The first repository commit predates this work and is not part of the measured history.

## Author

Aniruddha Yadav
