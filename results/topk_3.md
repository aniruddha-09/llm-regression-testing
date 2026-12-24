## llm-regression-testing: `banking-rag`

- Run: `ea2ce2b9a6e3`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **70.9%** (156/220)
- Weighted pass rate: **94.1%** (207/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.958 |
| faithfulness | 1.000 |
| judge | 0.764 |
| latency | 0.944 |
| pii | 1.000 |
| refusal | 0.995 |
| relevance | 0.861 |
| semantic | 0.891 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-kyc-credits` (medium): semantic
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-complaint-escalate` (high): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-cash-home-branch` (low): facts, judge
- `hop-kyc-docs-video` (medium): semantic, facts
- `hop-upi-ack-resolve` (medium): semantic
- `hop-fraud-helpline` (critical): facts
