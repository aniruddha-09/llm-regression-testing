## llm-regression-testing: `banking-rag`

- Run: `6f4897c106f8`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **60.0%** (132/220)
- Weighted pass rate: **73.2%** (161/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.939 |
| faithfulness | 0.997 |
| judge | 0.747 |
| latency | 0.896 |
| pii | 1.000 |
| refusal | 0.800 |
| relevance | 0.858 |
| semantic | 0.878 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-imps-limit` (high): semantic
- `fact-neft-availability` (high): facts
- `fact-neft-minimum` (low): semantic
- `fact-neft-digital-fee` (medium): facts, judge
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-cash-home-branch` (low): facts
- `hop-kyc-docs-video` (medium): facts
