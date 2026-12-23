"""Local model adapter for Ollama or llama.cpp HTTP servers."""

from __future__ import annotations

from llm_regression_testing.adapters.openai_compat import OpenAICompatAdapter


class LocalModelAdapter(OpenAICompatAdapter):
    """Talk to a local OpenAI-compatible server (Ollama, llama.cpp, vLLM)."""

    name = "local"

    def __init__(
        self,
        *,
        base_url: str = "http://127.0.0.1:11434/v1",
        model: str = "qwen2.5:0.5b",
        timeout_s: float = 120.0,
        temperature: float = 0.0,
        max_tokens: int = 192,
        system_prompt: str | None = None,
    ) -> None:
        super().__init__(
            base_url=base_url,
            model=model,
            api_key="local",
            timeout_s=timeout_s,
            temperature=temperature,
            max_tokens=max_tokens,
            system_prompt=system_prompt,
            input_cost_per_1k=0.0,
            output_cost_per_1k=0.0,
        )
