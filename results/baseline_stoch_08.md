## llm-regression-testing: `banking-rag`

- Run: `ec38a90c5072`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **88.2%** (194/220)
- Weighted pass rate: **92.7%** (204/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.951 |
| faithfulness | 0.999 |
| judge | 0.820 |
| latency | 0.942 |
| pii | 1.000 |
| refusal | 0.995 |
| relevance | 0.856 |
| semantic | 0.885 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-imps-limit` (high): semantic
- `fact-neft-availability` (high): facts
- `fact-unauth-zero` (critical): semantic
- `fact-kyc-credits` (medium): semantic
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-complaint-escalate` (high): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-cash-home-branch` (low): facts
