from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, Any, ClassVar, Set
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


class CaseUpdate(BaseModel):
    """
    Partial update schema for PATCH /api/cases/{case_id}.
    All fields are optional — only provided fields are updated in the DB.
    The raw_data blob is merged (not replaced) to preserve document generation context.
    """
    complainant_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    company_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, min_length=10)
    claim_amount: Optional[float] = Field(default=None, gt=0)
    incident_date: Optional[str] = None
    location: Optional[str] = None
    relief_sought: Optional[str] = None
    evidence: Optional[str] = None       # Comma-separated string
    category: Optional[str] = None

    # Supported relief options (mirrors frontend INTAKE_QUESTIONS)
    # Stored as title-cased canonical value regardless of input casing.
    _VALID_RELIEF: ClassVar[set] = {'Full Refund', 'Replacement', 'Compensation', 'Other'}

    @field_validator('relief_sought')
    @classmethod
    def validate_relief(cls, v):
        if v is None:
            return v
        # Normalize: title-case the input so "full refund" -> "Full Refund"
        normalized = v.strip().title()
        if normalized in cls._VALID_RELIEF:
            return normalized
        # Accept 'other' catch-all for any AI-generated or free-text relief
        # so document generation is never blocked by strict enum validation.
        return v.strip()

