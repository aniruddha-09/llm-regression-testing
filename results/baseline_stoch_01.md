## llm-regression-testing: `banking-rag`

- Run: `c4696110d467`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **78.2%** (172/220)
- Weighted pass rate: **80.5%** (177/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.903 |
| faithfulness | 1.000 |
| judge | 0.820 |
| latency | 0.925 |
| pii | 0.995 |
| refusal | 0.909 |
| relevance | 0.845 |
| semantic | 0.887 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-imps-complaint` (medium): semantic
- `fact-neft-minimum` (low): semantic
- `fact-neft-digital-fee` (medium): facts
- `fact-kyc-credits` (medium): facts
- `fact-reactivation-fee` (low): facts
- `hop-kyc-upi` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-complaint-escalate` (high): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
