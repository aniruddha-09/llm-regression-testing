## llm-regression-testing: `banking-rag`

- Run: `979a01ef8398`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **60.0%** (132/220)
- Weighted pass rate: **72.7%** (160/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.964 |
| faithfulness | 0.998 |
| judge | 0.758 |
| latency | 0.892 |
| pii | 0.973 |
| refusal | 0.768 |
| relevance | 0.865 |
| semantic | 0.879 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-neft-minimum` (low): semantic
- `fact-unauth-zero` (critical): semantic
- `fact-atm-fee` (low): judge
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-cash-home-branch` (low): facts
- `hop-kyc-docs-video` (medium): semantic, facts
- `hop-physical-vs-e` (low): facts
