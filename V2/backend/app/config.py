from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, Literal

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/jobsearch"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Embeddings
    EMBEDDING_PROVIDER: Literal["sentence-transformers", "ollama"] = "sentence-transformers"
    EMBEDDING_MODEL: str = "intfloat/multilingual-e5-small"
    EMBEDDING_DIMENSION: int = 384
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"

    # LLM (Optional)
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_CHAT_MODEL: str = "openai/gpt-4o-mini"

    # Connectors (ATS)
    ENABLE_GREENHOUSE: bool = True
    ENABLE_LEVER: bool = True
    ENABLE_ASHBY: bool = True

    # Connectors (Live)
    ENABLE_REMOTIVE: bool = True
    ENABLE_ARBEITNOW: bool = True
    ENABLE_JOBSPY: bool = False
    ENABLE_USAJOBS: bool = False
    USAJOBS_API_KEY: Optional[str] = None
    USAJOBS_USER_AGENT: Optional[str] = None

    # Ingestion
    ATS_INGEST_INTERVAL_HOURS: int = 6

    # App Config
    USE_MOCKS: bool = False
    SEARCH_RATE_LIMIT_PER_MIN: int = 10
    ENABLE_PERSONALIZATION: bool = True
    FRONTEND_URL: str = "http://localhost:3000"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
