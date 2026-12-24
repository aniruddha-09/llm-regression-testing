## llm-regression-testing: `banking-rag`

- Run: `2a186dc9ea16`
- Model: `qwen2.5:1.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **8.6%** (19/220)
- Weighted pass rate: **34.5%** (76/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.355 |
| faithfulness | 0.366 |
| judge | 0.141 |
| latency | 0.956 |
| pii | 1.000 |
| refusal | 1.000 |
| relevance | 0.843 |
| semantic | 0.778 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-availability` (high): facts, judge
- `fact-upi-limit` (high): facts, judge
- `fact-upi-temp-limit` (medium): faithfulness, facts, judge
- `fact-upi-success` (high): faithfulness, facts
- `fact-upi-autoreverse` (high): semantic, faithfulness, facts
- `fact-upi-dispute-window` (high): faithfulness, facts, judge
- `fact-upi-ack` (medium): faithfulness, facts, judge
- `fact-upi-resolve` (medium): faithfulness, facts, judge
- `fact-imps-limit` (high): faithfulness, facts, judge
- `fact-imps-speed` (medium): faithfulness, facts, judge
- `fact-imps-complaint` (medium): semantic, faithfulness, facts, judge
- `fact-neft-availability` (high): faithfulness, facts
