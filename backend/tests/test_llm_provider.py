import asyncio
from types import SimpleNamespace

import pytest

from app.services.llm_provider import (
    FakeLLMProvider,
    LLMProviderConfigError,
    build_llm_provider,
)


def test_fake_llm_provider_returns_fixed_answer() -> None:
    provider = FakeLLMProvider("Grounded answer [chunk:abc].")
    answer = asyncio.run(
        provider.generate(system_prompt="sys", user_prompt="user")
    )
    assert answer == "Grounded answer [chunk:abc]."


def test_build_llm_provider_validates_missing_api_key() -> None:
    cfg = SimpleNamespace(
        llm_provider="qwen",
        llm_api_key=None,
        llm_base_url="https://example.com/v1",
        llm_model="qwen3-max",
        llm_temperature=0.2,
        llm_max_tokens=200,
    )
    with pytest.raises(LLMProviderConfigError):
        build_llm_provider(cfg)
