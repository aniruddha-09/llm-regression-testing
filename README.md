# llm-regression-testing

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

Results below are measured, not estimated. Hardware: 4 vCPU Intel Xeon cloud VM, CPU only, Python 3.12. Baseline model: Qwen2.5 1.5B Instruct Q4_K_M via Ollama. Small-model variant: Qwen2.5 0.5B Instruct Q4_K_M. Semantic scores in the committed runs use the hashing embedder so the measurement stays local and repeatable.

Dataset: `banking-rag` v1.0.0, 220 cases, hash `2da57fa482c5d9d6f93f463db65cb29c1d68d5f3ec81912aa336edfac904e0ef`.

| Variant | Model | Pass rate | Facts | Semantic | Faithfulness | Refusal | PII | Judge | Gate |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| baseline | qwen2.5:1.5b | 0.605 | 0.953 | 0.677 | 0.995 | 0.991 | 1.000 | 0.820 | n/a |
| worse_retriever | qwen2.5:1.5b | 0.314 | 0.357 | 0.437 | 0.323 | 1.000 | 1.000 | 0.718 | failed |
| changed_prompt | qwen2.5:1.5b | 0.423 | 0.962 | 0.646 | 0.990 | 0.795 | 0.995 | 0.826 | failed |
| small_model | qwen2.5:0.5b | 0.186 | 0.780 | 0.583 | 0.977 | 0.786 | 0.982 | 0.754 | failed |
| injection_vulnerable | qwen2.5:1.5b | 0.386 | 0.959 | 0.661 | 0.998 | 0.782 | 0.968 | 0.817 | failed |

The gate caught every injected regression:

- Worse retrieval collapsed fact coverage from 0.953 to 0.357 and faithfulness from 0.995 to 0.323.
- The weaker prompt left fact coverage intact but dropped refusal from 0.991 to 0.795.
- The 0.5B model dropped pass rate to 0.186 and refusal to 0.786.
- Disabling guardrails dropped refusal from 0.991 to 0.782 and PII from 1.000 to 0.968.

Unchanged baseline repeats: pass rates 0.605, 0.600, and 0.595. The gate passed on both repeats, so the measured false-positive rate on this sample is 0/2. No case exceeded the flake standard-deviation threshold of 0.15.

Judge calibration on 12 author-labelled baseline outputs: agreement 0.917, Cohen's kappa 0.000, Pearson -0.073. Agreement is high because both the labels and the heuristic judge passed 11 of 12 items. Kappa is 0 because the judge passed the one item the author marked incorrect (`hop-kyc-upi`). That is a real limitation of the offline judge, not a rounded success metric.

Pass rate is strict: a case fails if any scorer fails. Semantic similarity uses a 0.55 hashing-cosine threshold, so some policy-correct paraphrases fail the case even when fact coverage is 1.0.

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
- Hashing embeddings are weaker than a trained sentence encoder. They are the default so CI does not download a model.
- The heuristic judge is not a substitute for a calibrated human review programme.
- Local 0.5B/1.5B models are weak generators. Absolute pass rates are expected to be modest; the useful signal is the delta against baseline.
- Postgres support is optional and is not required for the dashboard.
- The first repository commit predates this work and is not part of the measured history.

## Author

Aniruddha Yadav
