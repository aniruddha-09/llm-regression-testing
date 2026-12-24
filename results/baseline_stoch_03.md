## llm-regression-testing: `banking-rag`

- Run: `9000742597b3`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **88.6%** (195/220)
- Weighted pass rate: **92.3%** (203/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.944 |
| faithfulness | 0.996 |
| judge | 0.822 |
| latency | 0.939 |
| pii | 1.000 |
| refusal | 0.991 |
| relevance | 0.854 |
| semantic | 0.885 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-imps-limit` (high): semantic
- `fact-unauth-zero` (critical): semantic
- `fact-kyc-credits` (medium): semantic, facts
- `hop-upi-fail-dispute` (high): semantic, facts
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-cash-home-branch` (low): facts
- `hop-kyc-docs-video` (medium): facts
