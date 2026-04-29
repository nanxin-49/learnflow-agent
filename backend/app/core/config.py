import os
import warnings

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


DEPRECATED_ENV_ALIASES: dict[str, str] = {
    "OPENAI_API_KEY": "LLM_API_KEY",
    "OPENAI_BASE_URL": "LLM_BASE_URL",
    "CHAT_MODEL": "LLM_MODEL",
    "DASHSCOPE_API_KEY": "EMBEDDING_API_KEY",
    "EMBEDDING_DIMENSIONS": "EMBEDDING_DIMENSION",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="LearnFlow Agent", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")

    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/learnflow",
        alias="DATABASE_URL",
    )
    sql_echo: bool = Field(default=False, alias="SQL_ECHO")
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    object_storage_endpoint: str = Field(
        default="http://localhost:9000",
        alias="OBJECT_STORAGE_ENDPOINT",
    )
    object_storage_bucket: str = Field(default="learnflow", alias="OBJECT_STORAGE_BUCKET")
    object_storage_access_key: str = Field(
        default="minioadmin",
        alias="OBJECT_STORAGE_ACCESS_KEY",
    )
    object_storage_secret_key: str = Field(
        default="minioadmin",
        alias="OBJECT_STORAGE_SECRET_KEY",
    )
    chunk_size: int = Field(default=1000, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=150, alias="CHUNK_OVERLAP")

    embedding_provider: str = Field(default="qwen", alias="EMBEDDING_PROVIDER")
    embedding_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("EMBEDDING_API_KEY", "DASHSCOPE_API_KEY"),
    )
    embedding_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        alias="EMBEDDING_BASE_URL",
    )
    embedding_model: str = Field(default="text-embedding-v3", alias="EMBEDDING_MODEL")
    embedding_dimension: int = Field(
        default=1024,
        validation_alias=AliasChoices("EMBEDDING_DIMENSION", "EMBEDDING_DIMENSIONS"),
    )
    embedding_batch_size: int = Field(default=10, alias="EMBEDDING_BATCH_SIZE")

    llm_provider: str = Field(default="qwen", alias="LLM_PROVIDER")
    llm_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("LLM_API_KEY", "OPENAI_API_KEY"),
    )
    llm_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        validation_alias=AliasChoices("LLM_BASE_URL", "OPENAI_BASE_URL"),
    )
    llm_model: str = Field(
        default="qwen3-max",
        validation_alias=AliasChoices("LLM_MODEL", "CHAT_MODEL"),
    )
    llm_temperature: float = Field(default=0.2, alias="LLM_TEMPERATURE")
    llm_max_tokens: int = Field(default=800, alias="LLM_MAX_TOKENS")
    default_user_email: str = Field(
        default="default-user@learnflow.local",
        alias="DEFAULT_USER_EMAIL",
    )
    default_user_name: str = Field(
        default="Default User",
        alias="DEFAULT_USER_NAME",
    )

    @property
    def database_url_sync(self) -> str:
        if self.database_url.startswith("postgresql+asyncpg://"):
            return self.database_url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
        return self.database_url

    @property
    def embedding_dimensions(self) -> int:
        # Backward-compatible alias used by existing model definitions.
        return self.embedding_dimension


def warn_deprecated_env_aliases() -> list[str]:
    messages: list[str] = []
    for deprecated_name, canonical_name in DEPRECATED_ENV_ALIASES.items():
        deprecated_value = os.getenv(deprecated_name)
        if not deprecated_value:
            continue
        canonical_value = os.getenv(canonical_name)
        if canonical_value:
            message = (
                f"Environment variable '{deprecated_name}' is deprecated and ignored "
                f"because '{canonical_name}' is already set."
            )
        else:
            message = (
                f"Environment variable '{deprecated_name}' is deprecated. "
                f"Please migrate to '{canonical_name}'."
            )
        warnings.warn(message, UserWarning, stacklevel=2)
        messages.append(message)
    return messages


settings = Settings()
warn_deprecated_env_aliases()
