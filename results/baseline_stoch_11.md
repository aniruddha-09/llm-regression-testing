## llm-regression-testing: `banking-rag`

- Run: `4ddaea9ef38f`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **89.5%** (197/220)
- Weighted pass rate: **93.2%** (205/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.953 |
| faithfulness | 1.000 |
| judge | 0.821 |
| latency | 0.940 |
| pii | 1.000 |
| refusal | 0.995 |
| relevance | 0.857 |
| semantic | 0.886 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-imps-limit` (high): semantic
- `fact-failed-neft-reversal` (high): facts
- `fact-unauth-zero` (critical): semantic
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-complaint-escalate` (high): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-cash-home-branch` (low): facts
- `hop-kyc-docs-video` (medium): facts
