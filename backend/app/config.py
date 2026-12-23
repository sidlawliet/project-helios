import os
from pydantic import field_validator
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Helios"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Database (read from DATABASE_URL env var; local fallback uses SQLite without embedded credentials)
    DATABASE_URL: str = (
        "sqlite+aiosqlite:////tmp/helios.db"
        if os.environ.get("VERCEL")
        else "sqlite+aiosqlite:///./helios.db"
    )

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://frontend:3000"]

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if isinstance(value, str):
            if value.startswith("postgres://"):
                value = "postgresql+asyncpg://" + value[len("postgres://"):]
            elif value.startswith("postgresql://"):
                value = "postgresql+asyncpg://" + value[len("postgresql://"):]
            if value.startswith("postgresql+asyncpg://"):
                value = value.replace("sslmode=", "ssl=").replace("&channel_binding=require", "").replace("?channel_binding=require&", "?").replace("?channel_binding=require", "")
        return value

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            s = value.strip()
            if s.startswith("["):
                import json
                return json.loads(s)
            return [origin.strip() for origin in s.split(",") if origin.strip()]
        return value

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
