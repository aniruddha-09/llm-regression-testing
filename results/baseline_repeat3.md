## llm-regression-testing: `banking-rag`

- Run: `fc13a72f21ac`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `bb5d628b308e`
- Pass rate: **60.5%** (133/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.953 |
| faithfulness | 0.995 |
| judge | 0.820 |
| latency | 0.933 |
| pii | 1.000 |
| refusal | 0.991 |
| relevance | 0.785 |
| semantic | 0.677 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): semantic, facts
- `fact-imps-limit` (high): semantic
- `fact-neft-availability` (high): semantic
- `fact-failed-neft-reversal` (high): semantic
- `fact-pin-sharing` (critical): semantic
- `fact-unauth-zero` (critical): semantic
- `fact-atm-complaint` (high): semantic
- `fact-kyc-docs` (high): semantic
- `fact-kyc-freeze` (high): semantic
- `fact-kyc-credits` (medium): semantic
- `fact-minor-operate` (medium): semantic
