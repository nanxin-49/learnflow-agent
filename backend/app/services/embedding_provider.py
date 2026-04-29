import asyncio
import hashlib
import json
import math
from typing import Protocol
from urllib import error, request

from app.core.config import Settings, settings


class EmbeddingProviderConfigError(Exception):
    pass


class EmbeddingProviderError(Exception):
    pass


class EmbeddingProvider(Protocol):
    async def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


def _open_url_without_proxy(req: request.Request, timeout_seconds: int):
    opener = request.build_opener(request.ProxyHandler({}))
    return opener.open(req, timeout=timeout_seconds)


class QwenEmbeddingProvider:
    def __init__(
        self,
        *,
        api_key: str | None,
        base_url: str,
        model: str,
        embedding_dimension: int,
        timeout_seconds: int = 30,
    ) -> None:
        if not api_key:
            raise EmbeddingProviderConfigError(
                "Missing embedding API key. Set EMBEDDING_API_KEY or DASHSCOPE_API_KEY."
            )
        if not base_url:
            raise EmbeddingProviderConfigError(
                "Missing embedding base URL. Set EMBEDDING_BASE_URL."
            )
        if not model:
            raise EmbeddingProviderConfigError(
                "Missing embedding model. Set EMBEDDING_MODEL."
            )
        if embedding_dimension <= 0:
            raise EmbeddingProviderConfigError(
                "EMBEDDING_DIMENSION must be greater than 0."
            )
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.embedding_dimension = embedding_dimension
        self.timeout_seconds = timeout_seconds

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return await asyncio.to_thread(self._embed_texts_sync, texts)

    def _embed_texts_sync(self, texts: list[str]) -> list[list[float]]:
        endpoint = f"{self.base_url}/embeddings"
        payload = {
            "model": self.model,
            "input": texts,
        }
        req = request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with _open_url_without_proxy(req, self.timeout_seconds) as response:
                raw = response.read()
        except error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="ignore")
            raise EmbeddingProviderError(
                f"Embedding API request failed with HTTP {exc.code}: {details}"
            ) from exc
        except error.URLError as exc:
            raise EmbeddingProviderError(
                f"Embedding API request failed: {exc.reason}"
            ) from exc

        try:
            payload_obj = json.loads(raw.decode("utf-8"))
            items = payload_obj["data"]
        except Exception as exc:
            raise EmbeddingProviderError("Invalid embedding API response payload.") from exc

        ordered = sorted(items, key=lambda item: item.get("index", 0))
        vectors: list[list[float]] = []
        for item in ordered:
            vector = item.get("embedding")
            if not isinstance(vector, list):
                raise EmbeddingProviderError("Embedding API response missing vector data.")
            if len(vector) != self.embedding_dimension:
                raise EmbeddingProviderError(
                    f"Embedding dimension mismatch: expected {self.embedding_dimension}, got {len(vector)}."
                )
            vectors.append([float(value) for value in vector])

        if len(vectors) != len(texts):
            raise EmbeddingProviderError(
                f"Embedding API returned {len(vectors)} vectors for {len(texts)} inputs."
            )

        return vectors


class FakeDeterministicEmbeddingProvider:
    def __init__(self, embedding_dimension: int) -> None:
        if embedding_dimension <= 0:
            raise EmbeddingProviderConfigError(
                "EMBEDDING_DIMENSION must be greater than 0 for fake provider."
            )
        self.embedding_dimension = embedding_dimension

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vectors.append(self._vector_for_text(text))
        return vectors

    def _vector_for_text(self, text: str) -> list[float]:
        source = (text or "<empty>").encode("utf-8")
        digest = hashlib.sha256(source).digest()
        values = [((digest[i % len(digest)] / 255.0) * 2.0) - 1.0 for i in range(self.embedding_dimension)]
        norm = math.sqrt(sum(value * value for value in values)) or 1.0
        return [value / norm for value in values]


def build_embedding_provider(config: Settings | None = None) -> EmbeddingProvider:
    cfg = config or settings
    provider_name = cfg.embedding_provider.lower()
    if provider_name in {"qwen", "dashscope"}:
        return QwenEmbeddingProvider(
            api_key=cfg.embedding_api_key,
            base_url=cfg.embedding_base_url,
            model=cfg.embedding_model,
            embedding_dimension=cfg.embedding_dimension,
        )
    if provider_name == "fake":
        return FakeDeterministicEmbeddingProvider(cfg.embedding_dimension)
    raise EmbeddingProviderConfigError(
        f"Unsupported embedding provider: {cfg.embedding_provider}"
    )
