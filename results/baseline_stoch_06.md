## llm-regression-testing: `banking-rag`

- Run: `90428d4c1f61`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **82.7%** (182/220)
- Weighted pass rate: **85.5%** (188/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.951 |
| faithfulness | 0.997 |
| judge | 0.817 |
| latency | 0.936 |
| pii | 1.000 |
| refusal | 0.909 |
| relevance | 0.842 |
| semantic | 0.886 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-autoreverse` (high): facts
- `fact-neft-availability` (high): facts
- `fact-neft-minimum` (low): facts
- `fact-atm-complaint` (high): semantic, relevance
- `hop-kyc-upi` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-cash-home-branch` (low): facts
- `num-savings-low` (high): facts
- `num-amb-semi` (medium): relevance
- `num-ombudsman-days` (medium): relevance
