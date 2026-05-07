from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from app.models.case import CaseStatus

class CaseCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=10)
    incident_date: str
    claim_amount: float = Field(..., gt=0)
    category: str
    location: Optional[str] = None      # State/city for Legal GPS personalization
    status: Optional[CaseStatus] = CaseStatus.in_progress
    session_id: Optional[str] = None

    # ── Intake fields persisted from chat (source of truth for document generation) ──
    complainant_name: Optional[str] = None
    company_name: Optional[str] = None
    evidence: Optional[str] = None      # Comma-separated
    relief_sought: Optional[str] = None
    raw_data: Optional[Dict[str, Any]] = None      # JSON string of full intake_data blob

class CaseResponse(CaseCreate):
    id: int
    created_at: datetime
    user_id: Optional[int]

    class Config:
        from_attributes = True
