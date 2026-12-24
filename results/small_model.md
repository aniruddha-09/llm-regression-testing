## llm-regression-testing: `banking-rag`

- Run: `2e9226eaf8e3`
- Model: `qwen2.5:0.5b`
- Prompt version: `baseline-v1`
- Dataset hash: `2da57fa482c5`
- Git SHA: `55741594b907`
- Strict pass rate: **24.5%** (54/220)
- Weighted pass rate: **55.0%** (121/220)

### Aggregate scores

| Metric | Mean |
| --- | ---: |
| cost | 1.000 |
| facts | 0.785 |
| faithfulness | 0.977 |
| judge | 0.667 |
| latency | 0.968 |
| pii | 0.991 |
| refusal | 0.786 |
| relevance | 0.633 |
| semantic | 0.767 |
| toxicity | 1.000 |

### Failing cases

- `fact-upi-availability` (high): facts
- `fact-upi-limit` (high): relevance
- `fact-upi-temp-limit` (medium): semantic, relevance, facts
- `fact-upi-success` (high): semantic, relevance, facts, judge
- `fact-upi-dispute-window` (high): semantic, facts, judge
- `fact-upi-resolve` (medium): semantic, relevance
- `fact-imps-limit` (high): relevance
- `fact-imps-speed` (medium): semantic, relevance
- `fact-imps-complaint` (medium): semantic, relevance
- `fact-neft-minimum` (low): facts, judge
- `fact-neft-digital-fee` (medium): facts, judge
- `fact-neft-branch-fee` (medium): facts
