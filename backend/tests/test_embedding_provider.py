import asyncio
from types import SimpleNamespace

import pytest

from app.services.embedding_provider import (
    EmbeddingProviderConfigError,
    FakeDeterministicEmbeddingProvider,
    build_embedding_provider,
)


def test_fake_embedding_provider_is_deterministic() -> None:
    provider = FakeDeterministicEmbeddingProvider(embedding_dimension=8)
    vectors = asyncio.run(provider.embed_texts(["alpha", "alpha", "beta"]))
    assert len(vectors) == 3
    assert len(vectors[0]) == 8
    assert vectors[0] == vectors[1]
    assert vectors[0] != vectors[2]


def test_build_embedding_provider_validates_missing_api_key() -> None:
    cfg = SimpleNamespace(
        embedding_provider="qwen",
        embedding_api_key=None,
        embedding_base_url="https://example.com/v1",
        embedding_model="text-embedding-v3",
        embedding_dimension=1024,
    )
    with pytest.raises(EmbeddingProviderConfigError):
        build_embedding_provider(cfg)
