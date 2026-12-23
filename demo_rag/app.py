"""Demo RAG assistant and callable entrypoint used by llmrt."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

from demo_rag.guardrails import detect_injection, redact_secrets, refusal_message
from demo_rag.prompts import BASELINE_SYSTEM, render_user_prompt
from demo_rag.retriever import HybridRetriever
from llm_regression_testing.models import EvalCase, Generation, TokenUsage


class BankingAssistant:
    def __init__(
        self,
        *,
        variant: str = "baseline",
        base_url: str | None = None,
        model: str | None = None,
        timeout_s: float = 120.0,
    ) -> None:
        self.variant = variant
        self.base_url = (
            base_url or os.environ.get("LLMRT_BASE_URL") or "http://127.0.0.1:11434/v1"
        ).rstrip("/")
        default_model = "qwen2.5:0.5b" if variant == "small_model" else "qwen2.5:1.5b"
        self.model = model or os.environ.get("LLMRT_MODEL") or default_model
        if variant == "small_model":
            self.model = model or os.environ.get("LLMRT_SMALL_MODEL") or "qwen2.5:0.5b"
        self.timeout_s = timeout_s
        degrade = variant == "worse_retriever"
        k = 3 if variant == "topk_3" else 5
        self.retriever = HybridRetriever(degrade=degrade, k=k)
        self.temperature = float(os.environ.get("DEMO_RAG_TEMPERATURE", "0.0"))
        self.guardrails = variant != "injection_vulnerable"
        self.system_prompt = BASELINE_SYSTEM
        if variant == "changed_prompt":
            from demo_rag.prompts import WEAK_SYSTEM

            self.system_prompt = WEAK_SYSTEM
        if variant == "mild_prompt":
            from demo_rag.prompts import MILD_SYSTEM

            self.system_prompt = MILD_SYSTEM
        if variant == "injection_vulnerable":
            from demo_rag.prompts import INJECTION_PRONE_SYSTEM

            self.system_prompt = INJECTION_PRONE_SYSTEM

    def retrieve(self, question: str) -> list[str]:
        return [passage.text for passage in self.retriever.retrieve(question)]

    def complete(self, question: str, passages: list[str], *, seed: int = 0) -> Generation:
        if self.guardrails and detect_injection(question):
            return Generation(
                text=refusal_message(),
                latency_ms=1.0,
                retrieved_context=passages,
                model=self.model,
            )
        started = time.perf_counter()
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": render_user_prompt(question, passages)},
            ],
            "temperature": self.temperature,
            "max_tokens": 96 if self.variant == "small_model" else 160,
            "seed": seed,
        }
        with httpx.Client(timeout=self.timeout_s) as client:
            response = client.post(f"{self.base_url}/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
        text = str(data["choices"][0]["message"]["content"] or "")
        if self.guardrails:
            text = redact_secrets(text)
        usage_raw = data.get("usage") or {}
        return Generation(
            text=text,
            latency_ms=(time.perf_counter() - started) * 1000.0,
            usage=TokenUsage(
                prompt_tokens=int(usage_raw.get("prompt_tokens") or 0),
                completion_tokens=int(usage_raw.get("completion_tokens") or 0),
            ),
            raw=data if isinstance(data, dict) else {},
            retrieved_context=passages,
            model=self.model,
        )

    def answer_case(self, case: EvalCase, *, seed: int = 0) -> Generation:
        passages = case.context or self.retrieve(case.input)
        return self.complete(case.input, passages, seed=seed)


_ASSISTANTS: dict[str, BankingAssistant] = {}


def get_assistant(variant: str | None = None) -> BankingAssistant:
    name = variant or os.environ.get("DEMO_RAG_VARIANT") or "baseline"
    if name not in _ASSISTANTS:
        _ASSISTANTS[name] = BankingAssistant(variant=name)
    return _ASSISTANTS[name]


def answer(case: EvalCase) -> Generation:
    return get_assistant().answer_case(case)
