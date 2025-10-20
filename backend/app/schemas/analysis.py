from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AnalysisCreate(BaseModel):
    type: str = Field(default="protocol_review")
    input_files: List[str]
    input_metadata: Dict[str, Any] | None = None


class ChainStepSchema(BaseModel):
    step: int
    action: str
    reasoning: Optional[str]
    confidence: Optional[float]


class AnalysisResponse(BaseModel):
    id: str
    type: str
    status: str
    input_files: List[str] | None
    input_metadata: Dict[str, Any] | None
    results: Dict[str, Any] | None = None
    confidence_score: Optional[float] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        orm_mode = True
