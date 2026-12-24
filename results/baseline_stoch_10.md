## llm-regression-testing: `banking-rag`

- Run: `228ab51f8f5e`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **90.5%** (199/220)
- Weighted pass rate: **95.0%** (209/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.968 |
| faithfulness | 0.998 |
| judge | 0.822 |
| latency | 0.948 |
| pii | 1.000 |
| refusal | 0.991 |
| relevance | 0.856 |
| semantic | 0.890 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-neft-availability` (high): facts
- `fact-neft-minimum` (low): semantic
- `fact-kyc-credits` (medium): semantic
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): semantic
- `hop-intl-enable` (medium): semantic
- `hop-cash-home-branch` (low): facts
- `hop-kyc-docs-video` (medium): facts
- `hop-upi-ack-resolve` (medium): semantic
