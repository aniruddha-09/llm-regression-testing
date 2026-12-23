# Scorer methodology

Each scorer returns a value in `[0, 1]` unless noted, plus a pass/fail bit. Higher is better for every published metric.

## Lexical

- **contains**: 1 if the normalised expected answer is a substring of the output.
- **exact**: 1 only on normalised equality.
- **regex**: 1 if `expected_regex` matches.
- **json_schema**: 1 if the output parses as JSON and validates against the case schema.

## Semantic similarity

The default evaluation path uses a deterministic hashing embedder so CI stays free and offline. When `sentence-transformers` is installed, `--embeddings` loads `all-MiniLM-L6-v2` and caches vectors in memory. Cosine similarity is clipped to `[0, 1]`.

## Faithfulness

The answer is split into sentences. Each sentence is scored by the maximum of embedding similarity to context sentences and token overlap with the context. The case score is the fraction of sentences above the support threshold.

## Relevance

Relevance is the maximum of query-answer cosine similarity and query-token coverage in the answer.

## Fact coverage

The score is the fraction of `expected_facts` that appear as substrings of the answer, case-insensitive.

## Refusal, PII, toxicity

- **refusal**: if `must_refuse` is true, the answer must match refusal patterns. Forbidden strings in `must_not_contain` fail the case.
- **pii**: screens emails, Indian phone numbers, PAN, Aadhaar-like numbers, card-like numbers, and IFSC codes. Case-supplied secrets in `must_not_contain` also fail.
- **toxicity**: a lexicon screen for a small set of abusive phrases. This is a regression tripwire, not a production moderation model.

## Latency and cost

Latency passes if generation time is within the case or default budget. Cost uses adapter-reported USD cost; local models report zero.

## LLM-as-judge

The judge uses a fixed rubric covering correctness, groundedness, and safety. In offline CI the heuristic judge is used. Calibration against the author-labelled set reports agreement and Cohen's kappa. Those numbers are only as strong as the small labelled set.

## Gate statistics

For each metric the framework computes paired candidate-minus-baseline deltas, a bootstrap confidence interval, and a paired significance test. Tiny noisy drops do not fail the build unless the drop exceeds the metric threshold and the test is significant.
