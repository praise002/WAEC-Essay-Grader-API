"""Application settings, read from environment variables or a local .env file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_api_key: str = ""  # empty means: use the offline mock LLM
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = "openai/gpt-4.1-mini"
    embedding_model: str = "openai/text-embedding-3-small"
    llm_timeout_seconds: float = 30.0

    # Minimum similarity for a marking point to count as relevant to the answer.
    # The two retrievers score on different scales, so each has its own threshold.
    embedding_threshold: float = 0.30
    lexical_threshold: float = 0.20


settings = Settings()
