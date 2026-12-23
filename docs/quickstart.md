# Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest --cov=llm_regression_testing --cov-fail-under=90
```

Run the banking suite against a local Ollama model:

```bash
ollama pull qwen2.5:1.5b
llmrt run --suite datasets/banking_rag_v1.yaml --adapter local --model qwen2.5:1.5b --out results/local.json
```

Replay the committed cassette in CI:

```bash
llmrt run --suite datasets/banking_rag_v1.yaml --adapter cassette --cassette cassettes/banking_rag_baseline.json --model qwen2.5:1.5b --out results/ci_candidate.json
llmrt gate --baseline results/baseline.json --candidate results/ci_candidate.json --suite datasets/banking_rag_v1.yaml
```

Exit codes: `0` success, `1` gate failed, `2` usage error, `3` runtime error.
