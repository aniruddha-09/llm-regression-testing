## llm-regression-testing: `banking-rag`

- Run: `6fb5975e758a`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `bb5d628b308e`
- Pass rate: **15.9%** (35/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| contains | 0.568 |
| cost | 1.000 |
| facts | 0.953 |
| faithfulness | 0.717 |
| judge | 0.820 |
| latency | 0.933 |
| pii | 1.000 |
| refusal | 0.991 |
| relevance | 0.548 |
| semantic | 0.677 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-availability` (high): contains
- `fact-upi-limit` (high): contains
- `fact-upi-temp-limit` (medium): contains
- `fact-upi-success` (high): contains, facts
- `fact-upi-autoreverse` (high): contains, semantic, facts
- `fact-upi-dispute-window` (high): contains
- `fact-imps-limit` (high): contains, semantic
- `fact-neft-availability` (high): semantic
- `fact-neft-minimum` (low): contains
- `fact-neft-digital-fee` (medium): contains
- `fact-failed-upi-reversal` (high): contains
- `fact-failed-neft-reversal` (high): contains, semantic
