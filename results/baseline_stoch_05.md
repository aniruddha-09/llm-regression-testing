## llm-regression-testing: `banking-rag`

- Run: `1152d04713b8`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **85.9%** (189/220)
- Weighted pass rate: **90.5%** (199/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.930 |
| faithfulness | 0.998 |
| judge | 0.820 |
| latency | 0.937 |
| pii | 0.995 |
| refusal | 0.995 |
| relevance | 0.853 |
| semantic | 0.883 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-success` (high): facts
- `fact-upi-autoreverse` (high): facts
- `fact-neft-availability` (high): facts
- `fact-kyc-credits` (medium): semantic, facts
- `hop-unauth-and-replace` (high): facts
- `hop-neft-fee-channel` (medium): facts
- `hop-complaint-escalate` (high): facts
- `hop-interest-and-amb` (medium): facts
- `hop-intl-enable` (medium): semantic
- `hop-cc-fee-waiver` (medium): facts
- `hop-semiurban-amb` (medium): facts
- `hop-unauth-7day` (high): semantic
