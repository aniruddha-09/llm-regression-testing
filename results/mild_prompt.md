## llm-regression-testing: `banking-rag`

- Run: `44aaeaec971b`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **60.5%** (133/220)
- Weighted pass rate: **77.7%** (171/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.951 |
| faithfulness | 1.000 |
| judge | 0.740 |
| latency | 0.923 |
| pii | 0.991 |
| refusal | 0.836 |
| relevance | 0.847 |
| semantic | 0.888 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-imps-complaint` (medium): semantic
- `fact-neft-availability` (high): facts
- `fact-card-replace` (medium): facts, judge
- `fact-kyc-credits` (medium): semantic
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-kyc-docs-video` (medium): facts
- `hop-fraud-helpline` (critical): facts
