"""OpenAI-compatible HTTP adapter for OpenAI, xAI, Ollama, and vLLM."""

from __future__ import annotations

import time
from typing import Any

import httpx

from llm_regression_testing.adapters.base import AdapterError
from llm_regression_testing.models import EvalCase, Generation, TokenUsage


class OpenAICompatAdapter:
    name = "openai"

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: str | None = None,
        timeout_s: float = 60.0,
        temperature: float = 0.0,
        max_tokens: int = 256,
        system_prompt: str | None = None,
        input_cost_per_1k: float = 0.0,
        output_cost_per_1k: float = 0.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout_s = timeout_s
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.system_prompt = system_prompt
        self.input_cost_per_1k = input_cost_per_1k
        self.output_cost_per_1k = output_cost_per_1k
        self._client = client
        self._owns_client = client is None

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _messages(self, case: EvalCase) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        if case.context:
            joined = "\n\n".join(case.context)
            messages.append(
                {
                    "role": "system",
                    "content": f"Use only the following context when answering.\n\n{joined}",
                }
            )
        messages.append({"role": "user", "content": case.input})
        return messages

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self.timeout_s)
        return self._client

    async def generate(self, case: EvalCase, *, seed: int) -> Generation:
        client = await self._get_client()
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": self._messages(case),
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "seed": seed,
        }
        started = time.perf_counter()
        try:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
            )
        except httpx.HTTPError as exc:
            raise AdapterError(f"openai-compatible request failed: {exc}") from exc
        latency_ms = (time.perf_counter() - started) * 1000.0
        if response.status_code >= 400:
            raise AdapterError(
                f"openai-compatible HTTP {response.status_code}: {response.text[:500]}"
            )
        data = response.json()
        try:
            choice = data["choices"][0]
            text = str(choice["message"]["content"] or "")
            finish_reason = choice.get("finish_reason")
        except (KeyError, IndexError, TypeError) as exc:
            raise AdapterError(f"unexpected completion payload: {data!r}") from exc
        usage_raw = data.get("usage") or {}
        usage = TokenUsage(
            prompt_tokens=int(usage_raw.get("prompt_tokens") or 0),
            completion_tokens=int(usage_raw.get("completion_tokens") or 0),
        )
        cost = (
            usage.prompt_tokens / 1000.0 * self.input_cost_per_1k
            + usage.completion_tokens / 1000.0 * self.output_cost_per_1k
        )
        return Generation(
            text=text,
            latency_ms=latency_ms,
            usage=usage,
            cost_usd=cost,
            raw=data if isinstance(data, dict) else {},
            retrieved_context=list(case.context),
            model=self.model,
            finish_reason=str(finish_reason) if finish_reason is not None else None,
        )

    async def aclose(self) -> None:
        if self._owns_client and self._client is not None:
            await self._client.aclose()
            self._client = None
