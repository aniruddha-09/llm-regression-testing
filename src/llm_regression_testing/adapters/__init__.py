"""Target adapters that produce model generations."""

from llm_regression_testing.adapters.base import Adapter, AdapterError
from llm_regression_testing.adapters.callable_adapter import CallableAdapter
from llm_regression_testing.adapters.cassette import CassetteAdapter
from llm_regression_testing.adapters.local import LocalModelAdapter
from llm_regression_testing.adapters.openai_compat import OpenAICompatAdapter

__all__ = [
    "Adapter",
    "AdapterError",
    "CallableAdapter",
    "CassetteAdapter",
    "LocalModelAdapter",
    "OpenAICompatAdapter",
]
