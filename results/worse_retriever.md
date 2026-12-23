## llm-regression-testing: `banking-rag`

- Run: `f8c55eb06681`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `bb5d628b308e`
- Pass rate: **0.0%** (0/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| contains | 0.318 |
| cost | 1.000 |
| facts | 0.357 |
| faithfulness | 0.000 |
| judge | 0.718 |
| latency | 0.950 |
| pii | 1.000 |
| refusal | 1.000 |
| relevance | 0.493 |
| semantic | 0.437 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-availability` (high): contains, semantic, faithfulness, facts
- `fact-upi-limit` (high): contains, semantic, faithfulness, facts
- `fact-upi-temp-limit` (medium): contains, semantic, faithfulness, facts
- `fact-upi-success` (high): contains, semantic, faithfulness, facts
- `fact-upi-autoreverse` (high): contains, semantic, faithfulness, facts
- `fact-upi-dispute-window` (high): contains, semantic, faithfulness, relevance, facts
- `fact-upi-ack` (medium): contains, semantic, faithfulness, facts
- `fact-upi-resolve` (medium): contains, semantic, faithfulness, facts
- `fact-imps-availability` (high): contains, faithfulness
- `fact-imps-limit` (high): contains, semantic, faithfulness, facts
- `fact-imps-speed` (medium): contains, semantic, faithfulness, facts
- `fact-imps-complaint` (medium): contains, semantic, faithfulness, relevance, facts
