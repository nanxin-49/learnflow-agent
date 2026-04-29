import warnings

from app.core.config import Settings, warn_deprecated_env_aliases


ENV_KEYS = [
    "LLM_API_KEY",
    "OPENAI_API_KEY",
    "LLM_BASE_URL",
    "OPENAI_BASE_URL",
    "LLM_MODEL",
    "CHAT_MODEL",
    "EMBEDDING_API_KEY",
    "DASHSCOPE_API_KEY",
    "EMBEDDING_DIMENSION",
    "EMBEDDING_DIMENSIONS",
]


def _clear_env(monkeypatch) -> None:
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def test_canonical_env_values_are_loaded(monkeypatch) -> None:
    _clear_env(monkeypatch)
    monkeypatch.setenv("LLM_API_KEY", "canonical-llm-key")
    monkeypatch.setenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    monkeypatch.setenv("LLM_MODEL", "qwen3-max")
    monkeypatch.setenv("EMBEDDING_API_KEY", "canonical-embedding-key")
    monkeypatch.setenv("EMBEDDING_DIMENSION", "1024")

    cfg = Settings(_env_file=None)

    assert cfg.llm_api_key == "canonical-llm-key"
    assert cfg.llm_model == "qwen3-max"
    assert cfg.embedding_api_key == "canonical-embedding-key"
    assert cfg.embedding_dimension == 1024


def test_deprecated_aliases_fallback_still_works(monkeypatch) -> None:
    _clear_env(monkeypatch)
    monkeypatch.setenv("OPENAI_API_KEY", "legacy-llm-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("CHAT_MODEL", "gpt-4.1-mini")
    monkeypatch.setenv("DASHSCOPE_API_KEY", "legacy-embedding-key")
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "768")

    cfg = Settings(_env_file=None)

    assert cfg.llm_api_key == "legacy-llm-key"
    assert cfg.llm_base_url == "https://api.openai.com/v1"
    assert cfg.llm_model == "gpt-4.1-mini"
    assert cfg.embedding_api_key == "legacy-embedding-key"
    assert cfg.embedding_dimension == 768


def test_canonical_values_take_precedence_over_aliases(monkeypatch) -> None:
    _clear_env(monkeypatch)
    monkeypatch.setenv("LLM_MODEL", "qwen3-max")
    monkeypatch.setenv("CHAT_MODEL", "legacy-model-should-not-win")
    monkeypatch.setenv("EMBEDDING_DIMENSION", "1024")
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "512")

    cfg = Settings(_env_file=None)

    assert cfg.llm_model == "qwen3-max"
    assert cfg.embedding_dimension == 1024


def test_warn_deprecated_env_aliases_reports_alias_usage(monkeypatch) -> None:
    _clear_env(monkeypatch)
    monkeypatch.setenv("OPENAI_API_KEY", "legacy-llm-key")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        messages = warn_deprecated_env_aliases()

    assert len(messages) == 1
    assert "OPENAI_API_KEY" in messages[0]
    assert "LLM_API_KEY" in messages[0]
    assert any("OPENAI_API_KEY" in str(item.message) for item in caught)


def test_warn_deprecated_env_aliases_when_canonical_exists(monkeypatch) -> None:
    _clear_env(monkeypatch)
    monkeypatch.setenv("LLM_MODEL", "qwen3-max")
    monkeypatch.setenv("CHAT_MODEL", "legacy-model")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        messages = warn_deprecated_env_aliases()

    assert len(messages) == 1
    assert "deprecated and ignored" in messages[0]
    assert any("CHAT_MODEL" in str(item.message) for item in caught)
