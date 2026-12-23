"""Async suite runner with concurrency, retries, rate limits, and caching."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime
from pathlib import Path

from llm_regression_testing.adapters.base import Adapter, AdapterError
from llm_regression_testing.aggregates import compute_aggregates
from llm_regression_testing.cache import GenerationCache
from llm_regression_testing.gitinfo import git_sha
from llm_regression_testing.hashing import cache_key
from llm_regression_testing.models import (
    CaseResult,
    EvalCase,
    Generation,
    RunMetadata,
    RunResult,
    Score,
    Suite,
)
from llm_regression_testing.passing import apply_pass_policy
from llm_regression_testing.ratelimit import RateLimiter
from llm_regression_testing.retry import retry_async
from llm_regression_testing.scorers import LlmJudgeScorer, build_scorers
from llm_regression_testing.scorers.base import Scorer
from llm_regression_testing.suite import suite_dataset_hash


class Runner:
    def __init__(
        self,
        adapter: Adapter,
        *,
        scorers: list[Scorer] | None = None,
        judge: LlmJudgeScorer | None = None,
        concurrency: int = 4,
        retries: int = 2,
        rate_per_sec: float | None = None,
        cache_dir: str | Path | None = None,
        seed: int = 0,
        fail_fast: bool = False,
    ) -> None:
        self.adapter = adapter
        self.scorers = scorers
        self.judge = judge
        self.concurrency = max(1, concurrency)
        self.retries = retries
        self.rate_limiter = RateLimiter(rate_per_sec)
        self.cache = GenerationCache(cache_dir)
        self.seed = seed
        self.fail_fast = fail_fast

    async def run(self, suite: Suite) -> RunResult:
        started = datetime.now(UTC)
        run_id = uuid.uuid4().hex[:12]
        scorers = self.scorers if self.scorers is not None else build_scorers(suite.scorers)
        judge = self.judge
        if judge is None and "judge" in suite.scorers:
            judge = LlmJudgeScorer()
        semaphore = asyncio.Semaphore(self.concurrency)
        results: list[CaseResult | None] = [None] * len(suite.cases)

        async def worker(index: int, case: EvalCase) -> None:
            async with semaphore:
                results[index] = await self._run_case(suite, case, scorers, judge)

        await asyncio.gather(*(worker(i, case) for i, case in enumerate(suite.cases)))
        finished_cases = [case for case in results if case is not None]
        metadata = RunMetadata(
            run_id=run_id,
            suite_name=suite.name,
            suite_version=suite.version,
            dataset_hash=suite_dataset_hash(suite),
            git_sha=git_sha(),
            model=self.adapter.model,
            prompt_version=suite.prompt_version,
            adapter=self.adapter.name,
            seed=self.seed,
            started_at=started,
            finished_at=datetime.now(UTC),
        )
        return RunResult(
            metadata=metadata,
            cases=finished_cases,
            aggregates=compute_aggregates(finished_cases),
        )

    async def _run_case(
        self,
        suite: Suite,
        case: EvalCase,
        scorers: list[Scorer],
        judge: LlmJudgeScorer | None,
    ) -> CaseResult:
        key = cache_key(
            adapter=self.adapter.name,
            model=self.adapter.model,
            prompt_version=suite.prompt_version,
            case_id=case.id,
            user_input=case.input,
            context=list(case.context),
            seed=self.seed,
        )
        cached = self.cache.get(key)
        try:
            if cached is not None:
                generation = cached
                from_cache = True
            else:
                await self.rate_limiter.acquire()

                async def _call() -> Generation:
                    return await self.adapter.generate(case, seed=self.seed)

                generation = await retry_async(
                    _call,
                    retries=self.retries,
                    retry_on=(AdapterError, TimeoutError, OSError),
                )
                self.cache.put(key, generation)
                from_cache = False
        except Exception as exc:
            if self.fail_fast:
                raise
            empty = Generation(text="", latency_ms=0.0, model=self.adapter.model)
            return apply_pass_policy(
                CaseResult(
                    case_id=case.id,
                    tags=list(case.tags),
                    severity=case.severity,
                    generation=empty,
                    scores=[],
                    error=str(exc),
                ),
                suite.pass_policy,
            )
        scores: list[Score] = [scorer.score(case, generation) for scorer in scorers]
        if judge is not None:
            scores.append(await judge.ascore(case, generation))
        result = CaseResult(
            case_id=case.id,
            tags=list(case.tags),
            severity=case.severity,
            generation=generation,
            scores=scores,
            cached=from_cache,
        )
        return apply_pass_policy(result, suite.pass_policy)
