## llm-regression-testing: `banking-rag`

- Run: `bda61d32ec6d`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **88.2%** (194/220)
- Weighted pass rate: **91.4%** (201/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.930 |
| faithfulness | 0.993 |
| judge | 0.815 |
| latency | 0.930 |
| pii | 1.000 |
| refusal | 0.995 |
| relevance | 0.852 |
| semantic | 0.881 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-upi-resolve` (medium): facts
- `fact-imps-limit` (high): semantic
- `fact-neft-availability` (high): facts
- `fact-neft-digital-fee` (medium): facts
- `fact-kyc-credits` (medium): facts
- `hop-upi-fail-dispute` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): semantic, facts
- `hop-intl-enable` (medium): semantic
- `hop-cash-home-branch` (low): facts
