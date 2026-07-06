from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
import uuid


class AnalysisTrigger(BaseModel):
    repository_id: uuid.UUID


class AnalysisModuleResultResponse(BaseModel):
    module_name: str
    status: str
    progress: float
    findings: Optional[list[Any]] = None
    summary: Optional[str] = None
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}


class AnalysisResponse(BaseModel):
    id: uuid.UUID
    repository_id: uuid.UUID
    status: str
    overall_progress: float = 0.0
    result_summary: Optional[Any] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}
