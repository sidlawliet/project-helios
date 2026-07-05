from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime
import uuid


class RepositoryCreate(BaseModel):
    url: str
    branch: Optional[str] = "main"

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        if "." not in v:
            raise ValueError("URL must contain a domain with at least one dot")
        if "@" in v:
            raise ValueError("URL must not contain embedded credentials")
        return v


class RepositoryResponse(BaseModel):
    id: uuid.UUID
    name: str
    url: str
    status: str
    branch: str
    file_count: int = 0
    language_stats: Optional[dict] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class RepositoryListResponse(BaseModel):
    items: list[RepositoryResponse]
    total: int
    page: int
    per_page: int
