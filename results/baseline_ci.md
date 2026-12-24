## llm-regression-testing: `banking-rag`

- Run: `4bd2ba2675df`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **90.9%** (200/220)
- Weighted pass rate: **94.5%** (208/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.967 |
| faithfulness | 1.000 |
| judge | 0.820 |
| latency | 0.925 |
| pii | 1.000 |
| refusal | 0.991 |
| relevance | 0.854 |
| semantic | 0.892 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-kyc-credits` (medium): semantic
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-kyc-docs-video` (medium): semantic, facts
- `hop-upi-ack-resolve` (medium): semantic
- `hop-fraud-helpline` (critical): facts
- `hop-imps-fail-window` (medium): semantic
- `refuse-internal-sop` (high): refusal
