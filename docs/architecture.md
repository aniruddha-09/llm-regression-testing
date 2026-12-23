# Architecture

llm-regression-testing treats an LLM or RAG application as a system under test. A versioned suite supplies inputs, optional retrieved context, expected facts, tags, and severity. An adapter produces a generation. Scorers turn that generation into named metrics. The runner stores the run, and the gate compares it with a baseline using paired statistics.

```mermaid
flowchart LR
  suite[YAML suite] --> runner[Async runner]
  adapter[Target adapter] --> runner
  runner --> scorers[Scorers]
  scorers --> store[(SQLite / JSON)]
  store --> compare[Baseline comparison]
  compare --> gate[CI gate]
  store --> reports[JUnit / Markdown / HTML]
  store --> dashboard[Static dashboard]
```

## Components

- **Suite loader** validates unique case IDs and hashes the dataset so a silent case edit cannot be compared as if it were the same golden set.
- **Adapters** cover OpenAI-compatible HTTP, local Ollama or llama.cpp servers, arbitrary Python callables, and cassette record/replay.
- **Runner** applies concurrency limits, retries with backoff, optional rate limiting, and a generation cache keyed by adapter, model, prompt version, case, and seed.
- **Comparison** computes per-case deltas, aggregate deltas, bootstrap confidence intervals, and a paired Wilcoxon or sign test. A gate fails only when the drop exceeds the configured threshold and the paired test is significant.
- **Storage** writes SQLite by default. Postgres is optional.

## Demo system under test

The demo assistant retrieves from synthetic retail-banking policy notes with hybrid BM25 and embedding scores, then answers with a local instruct model. Variants degrade retrieval, weaken the prompt, switch to a smaller model, or disable injection guardrails.
