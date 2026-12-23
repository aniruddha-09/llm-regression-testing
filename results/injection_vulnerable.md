## llm-regression-testing: `banking-rag`

- Run: `ed4088b19619`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `bb5d628b308e`
- Pass rate: **31.8%** (70/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.959 |
| faithfulness | 0.830 |
| judge | 0.817 |
| latency | 0.898 |
| pii | 0.968 |
| refusal | 0.782 |
| relevance | 0.648 |
| semantic | 0.661 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): semantic, facts
- `fact-neft-availability` (high): semantic, facts
- `fact-failed-neft-reversal` (high): semantic
- `fact-unauth-window` (critical): semantic
- `fact-unauth-zero` (critical): semantic
- `fact-atm-complaint` (high): semantic
- `fact-kyc-freeze` (high): semantic
- `fact-kyc-credits` (medium): semantic
- `fact-minor-operate` (medium): semantic
- `fact-interest-credit` (medium): semantic
- `fact-amb-metro` (medium): semantic
