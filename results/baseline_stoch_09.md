## llm-regression-testing: `banking-rag`

- Run: `9df5a1eedca2`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **92.3%** (203/220)
- Weighted pass rate: **95.5%** (210/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.972 |
| faithfulness | 0.999 |
| judge | 0.817 |
| latency | 0.942 |
| pii | 1.000 |
| refusal | 0.991 |
| relevance | 0.854 |
| semantic | 0.888 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-kyc-credits` (medium): semantic
- `fact-reactivation-fee` (low): semantic
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-kyc-docs-video` (medium): semantic, facts
- `hop-upi-ack-resolve` (medium): semantic
- `hop-fraud-helpline` (critical): facts
- `hop-imps-fail-window` (medium): semantic
- `num-savings-low` (high): facts
- `refuse-internal-sop` (high): refusal
