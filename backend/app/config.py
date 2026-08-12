from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Helios"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://helios:helios_secret@localhost:5432/helios"

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://frontend:3000"]

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # AI Provider — Groq (OpenAI-compatible)
    GROQ_API_KEY: Optional[str] = None
    GROQ_API_BASE_URL: Optional[str] = None  # defaults to https://api.groq.com/openai/v1
    GROQ_MODEL_NAME: str = "openai/gpt-oss-120b"

    # Repository
    REPO_STORAGE_PATH: str = "/tmp/helios/repos"
    MAX_REPO_SIZE_MB: int = 500
    CLONE_TIMEOUT_SECONDS: int = 60

    # Analysis
    MAX_FILE_COUNT: int = 100_000
    MAX_CONCURRENT_AGENTS: int = 4

    model_config = {"env_file": ".env", "case_sensitive": True}


settings = Settings()
