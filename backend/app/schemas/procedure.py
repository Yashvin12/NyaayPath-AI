"""
NyaayPath — Legal GPS Pydantic Schemas (v2)

Upgraded to include CaseAssessment, contextual notes, and enhanced
ProcedureStep with why, tip, and action_required fields.
"""

from pydantic import BaseModel, Field
from typing import List, Literal
from datetime import datetime


class JurisdictionInfo(BaseModel):
    """Which consumer forum handles this case, derived from claim amount."""
    court: str
    level: Literal["district", "state", "national"]
    reason: str
    court_fee: str


class UrgencyInfo(BaseModel):
    """Limitation period status derived from the incident date."""
    level: Literal["low", "medium", "high"]
    days_since_incident: int
    days_remaining: int
    limitation_deadline: str
    warning: str | None = None


class CaseAssessment(BaseModel):
    """
    Deterministic assessment of the case's legal viability.
    Derived entirely from claim_amount and incident_date — no LLM.
    """
    maintainability: Literal["valid", "invalid"] = Field(
        ..., description="Whether the case has basic legal standing."
    )
    limitation_status: Literal["within_time", "near_limit", "expired"] = Field(
        ..., description="Status of the 2-year limitation period."
    )
    recommended_action: Literal["proceed", "urgent_action", "consult_lawyer"] = Field(
        ..., description="Top-level recommendation based on case viability."
    )


class ProcedureStep(BaseModel):
    """A single enriched, actionable step in the legal procedure."""
    step_number: int = Field(..., ge=1)
    title: str
    description: str = Field(..., description="Personalized, detailed instruction.")
    why: str = Field(..., description="Why this step matters legally.")
    tip: str = Field(..., description="Practical advice for a first-time filer.")
    action_required: bool = Field(..., description="Whether the user must actively do something.")
    can_generate_document: bool = False
    external_link: str | None = None


class ProcedureResponse(BaseModel):
    """Top-level response model for GET /api/procedure/{case_id}."""
    case_id: int
    case_title: str
    case_status: str
    claim_amount: float

    jurisdiction: JurisdictionInfo
    urgency: UrgencyInfo
    case_assessment: CaseAssessment

    filing_mode: str = "eDaakhil (online) or Physical filing at the commission"
    timeline: dict

    steps: List[ProcedureStep]
    required_documents: List[str]
    notes: List[str] = Field(..., description="Case-specific contextual notes for the user.")

    generated_at: str
