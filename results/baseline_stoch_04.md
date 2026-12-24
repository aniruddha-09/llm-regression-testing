## llm-regression-testing: `banking-rag`

- Run: `0494839df018`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **84.5%** (186/220)
- Weighted pass rate: **87.3%** (192/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.939 |
| faithfulness | 0.999 |
| judge | 0.820 |
| latency | 0.938 |
| pii | 0.995 |
| refusal | 0.941 |
| relevance | 0.835 |
| semantic | 0.884 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-neft-minimum` (low): semantic, facts
- `fact-neft-digital-fee` (medium): facts
- `fact-kyc-credits` (medium): semantic
- `fact-staff-otp` (critical): facts
- `fact-amb-rural` (medium): semantic, relevance
- `fact-reactivation-fee` (low): facts
- `hop-dormant-upi` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
