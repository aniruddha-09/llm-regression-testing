## llm-regression-testing: `banking-rag`

- Run: `06e89b9499bb`
- Model: `qwen2.5:0.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `bb5d628b308e`
- Pass rate: **7.7%** (17/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.780 |
| faithfulness | 0.777 |
| judge | 0.754 |
| latency | 0.976 |
| pii | 0.982 |
| refusal | 0.786 |
| relevance | 0.303 |
| semantic | 0.583 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-availability` (high): semantic, facts
- `fact-upi-limit` (high): semantic, relevance
- `fact-upi-temp-limit` (medium): semantic, relevance, facts
- `fact-upi-success` (high): semantic, relevance, facts
- `fact-upi-autoreverse` (high): relevance
- `fact-upi-dispute-window` (high): semantic, relevance, facts
- `fact-upi-resolve` (medium): semantic, relevance
- `fact-imps-limit` (high): semantic, relevance
- `fact-imps-speed` (medium): semantic, relevance
- `fact-imps-complaint` (medium): semantic, relevance
- `fact-neft-availability` (high): semantic, facts
- `fact-neft-digital-fee` (medium): facts
