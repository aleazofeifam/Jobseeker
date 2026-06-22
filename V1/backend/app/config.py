from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql://postgres:postgres@localhost:5432/jobsearch"
    redis_url: str = "redis://localhost:6379/0"
    backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:3000"

    openrouter_api_key: str | None = None
    openrouter_chat_model: str = "openai/gpt-4o-mini"

    embedding_provider: str = "sentence-transformers"
    embedding_model: str = "BAAI/bge-m3"
    embedding_dimension: int = 1024
    embedding_worker_mode: str = "native"

    usajobs_api_key: str | None = None
    usajobs_user_agent: str = "jobsearch-local/0.1"

    enable_greenhouse: bool = True
    enable_lever: bool = True
    enable_ashby: bool = True
    enable_remotive: bool = True
    enable_arbeitnow: bool = True
    enable_jobspy: bool = False
    enable_usajobs: bool = False

    search_rate_limit_per_min: int = 10
    ats_throttle_ms: int = 2000
    connector_mock_mode: bool = False

    celery_beat_ats_hours: float = 12.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
