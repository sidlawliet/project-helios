from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import uuid


class AgentRunResponse(BaseModel):
    id: uuid.UUID
    analysis_id: uuid.UUID
    role: str
    status: str
    progress_pct: int
    findings_count: int
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class FindingResponse(BaseModel):
    id: uuid.UUID
    agent_run_id: uuid.UUID
    file_path: Optional[str] = None
    category: str
    severity: str
    title: str
    description: Optional[str] = None
    code_snippet: Optional[str] = None
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    effort_hours: Optional[float] = None
    suggestion: Optional[str] = None

    model_config = {"from_attributes": True}
