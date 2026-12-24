## llm-regression-testing: `banking-rag`

- Run: `bc79abe4a0e0`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **91.4%** (201/220)
- Weighted pass rate: **94.1%** (207/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.960 |
| faithfulness | 0.999 |
| judge | 0.821 |
| latency | 0.939 |
| pii | 1.000 |
| refusal | 0.995 |
| relevance | 0.851 |
| semantic | 0.890 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-neft-digital-fee` (medium): facts
- `fact-failed-neft-reversal` (high): facts
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-kyc-docs-video` (medium): facts
- `hop-upi-ack-resolve` (medium): semantic
- `hop-fraud-helpline` (critical): facts
- `hop-imps-fail-window` (medium): semantic
