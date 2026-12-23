from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from llm_regression_testing.adapters.base import AdapterError
from llm_regression_testing.adapters.callable_adapter import CallableAdapter
from llm_regression_testing.adapters.cassette import CassetteAdapter
from llm_regression_testing.adapters.local import LocalModelAdapter
from llm_regression_testing.adapters.openai_compat import OpenAICompatAdapter
from llm_regression_testing.models import Generation
from tests.conftest import make_case, make_generation


@pytest.mark.asyncio
async def test_callable_adapter_string_dict_and_generation() -> None:
    case = make_case()
    adapter = CallableAdapter(lambda _case: "hello")
    result = await adapter.generate(case, seed=0)
    assert result.text == "hello"
    adapter = CallableAdapter(lambda _case: {"answer": "from-dict", "prompt_tokens": 3})
    result = await adapter.generate(case, seed=0)
    assert result.text == "from-dict"
    adapter = CallableAdapter(lambda _case: make_generation("gen"))
    result = await adapter.generate(case, seed=0)
    assert result.text == "gen"

    async def async_target(_case: object) -> str:
        return "async"

    result = await CallableAdapter(async_target).generate(case, seed=0)
    assert result.text == "async"
    with pytest.raises(AdapterError):
        await CallableAdapter(lambda _case: 123).generate(case, seed=0)

    def boom(_case: object) -> str:
        raise RuntimeError("nope")

    with pytest.raises(AdapterError):
        await CallableAdapter(boom).generate(case, seed=0)
    await adapter.aclose()


@pytest.mark.asyncio
async def test_openai_compat_adapter_success_and_errors() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/chat/completions"):
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": "NEFT is 24x7"}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 11, "completion_tokens": 5},
                },
            )
        return httpx.Response(404, json={"error": "missing"})

    transport = httpx.MockTransport(handler)
    client = httpx.AsyncClient(transport=transport, base_url="http://example.test")
    adapter = OpenAICompatAdapter(
        base_url="http://example.test/v1",
        model="demo",
        api_key="k",
        client=client,
        input_cost_per_1k=0.1,
        output_cost_per_1k=0.2,
        system_prompt="You are a bank assistant.",
    )
    generation = await adapter.generate(make_case(), seed=7)
    assert "NEFT" in generation.text
    assert generation.usage.prompt_tokens == 11
    assert generation.cost_usd > 0
    await adapter.aclose()
    await client.aclose()

    bad = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _request: httpx.Response(500, text="fail")),
    )
    adapter = OpenAICompatAdapter(base_url="http://example.test/v1", model="demo", client=bad)
    with pytest.raises(AdapterError):
        await adapter.generate(make_case(), seed=0)
    await bad.aclose()

    weird = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _request: httpx.Response(200, json={"choices": []})),
    )
    adapter = OpenAICompatAdapter(base_url="http://example.test/v1", model="demo", client=weird)
    with pytest.raises(AdapterError):
        await adapter.generate(make_case(), seed=0)
    await weird.aclose()


@pytest.mark.asyncio
async def test_cassette_record_and_replay(tmp_path: Path) -> None:
    path = tmp_path / "cassette.json"
    inner = CallableAdapter(lambda _case: "recorded-answer", model="stub")
    recorder = CassetteAdapter(path, inner=inner, mode="record", model="stub")
    first = await recorder.generate(make_case(), seed=0)
    assert first.text == "recorded-answer"
    await recorder.aclose()
    replay = CassetteAdapter(path, mode="replay", model="stub")
    second = await replay.generate(make_case(), seed=0)
    assert second.text == "recorded-answer"
    with pytest.raises(AdapterError):
        await replay.generate(make_case(id="other"), seed=0)
    with pytest.raises(ValueError):
        CassetteAdapter(path, mode="nope")
    empty = CassetteAdapter(tmp_path / "missing.json", mode="record")
    with pytest.raises(AdapterError):
        await empty.generate(make_case(), seed=0)


@pytest.mark.asyncio
async def test_cassette_auto_records_on_miss(tmp_path: Path) -> None:
    path = tmp_path / "auto.json"
    inner = CallableAdapter(lambda case: f"answer:{case.id}", model="stub")
    adapter = CassetteAdapter(path, inner=inner, mode="auto", model="stub")
    generation = await adapter.generate(make_case(), seed=0)
    assert generation.text == "answer:case-1"
    again = await adapter.generate(make_case(), seed=0)
    assert again.text == "answer:case-1"


def test_local_adapter_defaults() -> None:
    adapter = LocalModelAdapter()
    assert adapter.name == "local"
    assert adapter.model == "qwen2.5:0.5b"


@pytest.mark.asyncio
async def test_openai_network_error() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    adapter = OpenAICompatAdapter(base_url="http://example.test/v1", model="demo", client=client)
    with pytest.raises(AdapterError):
        await adapter.generate(make_case(), seed=0)
    await client.aclose()


def test_generation_model_roundtrip() -> None:
    generation = make_generation()
    restored = Generation.model_validate(generation.model_dump())
    assert restored.text == generation.text
