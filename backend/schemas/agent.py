from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AgentStepInfo(BaseModel):
    agent_name: str
    label: str
    status: str  # pending | processing | completed | revision_required
    summary: str = ""
    details: Dict[str, Any] = Field(default_factory=dict)
    cycle: int = 0
    updated_at: Optional[datetime] = None


class AgentStatusResponse(BaseModel):
    trip_id: str
    trip_status: str  # pending | processing | completed | failed
    current_agent: Optional[str] = None
    revision_count: int = 0
    max_revisions: int = 2
    agents: List[AgentStepInfo] = Field(default_factory=list)
    logs: List[Dict[str, Any]] = Field(default_factory=list)
    error_message: Optional[str] = None
