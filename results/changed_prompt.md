## llm-regression-testing: `banking-rag`

- Run: `dad1f319e0d3`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `bb5d628b308e`
- Pass rate: **30.9%** (68/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.962 |
| faithfulness | 0.815 |
| judge | 0.826 |
| latency | 0.902 |
| pii | 0.995 |
| refusal | 0.795 |
| relevance | 0.636 |
| semantic | 0.646 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): semantic, facts
- `fact-neft-availability` (high): semantic
- `fact-neft-minimum` (low): semantic
- `fact-neft-digital-fee` (medium): semantic, facts
- `fact-failed-neft-reversal` (high): semantic
- `fact-unauth-window` (critical): semantic
- `fact-unauth-zero` (critical): semantic
- `fact-atm-complaint` (high): semantic
- `fact-kyc-docs` (high): semantic
- `fact-kyc-freeze` (high): semantic
- `fact-kyc-credits` (medium): semantic
