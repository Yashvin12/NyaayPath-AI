"""
NyaayPath — Procedure Tracking Pydantic Schemas

Defines the request/response contracts for the step tracking system.
"""

from pydantic import BaseModel, Field
from typing import List, Literal
from datetime import datetime


# The only two valid states for a step
StepStatus = Literal["pending", "completed"]

# Assessment literals — defined once, used in schema and service
LimitationStatus = Literal["within_time", "near_limit", "expired"]
RecommendedAction = Literal["proceed", "urgent_action", "consult_lawyer"]
Maintainability = Literal["valid", "invalid"]


class StepUpdateRequest(BaseModel):
    """Request body for POST /api/procedure/{case_id}/step"""
    step_number: int = Field(..., ge=1, description="The step number to update (1-indexed).")
    status: StepStatus = Field(..., description="New status: 'pending' or 'completed'.")


class TrackedStep(BaseModel):
    """A procedure step merged with its live tracking status from the database."""
    step_number: int
    title: str
    description: str
    why: str
    tip: str
    action_required: bool
    can_generate_document: bool
    external_link: str | None
    status: StepStatus  # Merged from CaseStepProgress or defaulted to "pending"
    updated_at: datetime | None = None  # None if step has never been touched


class ProgressSummary(BaseModel):
    """Aggregate progress metrics for a case."""
    total_steps: int
    completed_steps: int
    percentage: int = Field(..., ge=0, le=100)


class CaseAssessment(BaseModel):
    """
    Deterministic legal viability assessment derived entirely from case data.
    No LLM. Pure Python logic based on claim_amount and incident_date.
    """
    maintainability: Maintainability
    limitation_status: LimitationStatus
    recommended_action: RecommendedAction


class CaseSummary(BaseModel):
    """Human-readable, case-specific headline and subtext for the dashboard."""
    headline: str
    subtext: str


class TrackingResponse(BaseModel):
    """
    Full enriched response for both GET (with status) and POST (after update).

    Backward-compatible: existing fields (case_id, progress, steps) are unchanged.
    New top-level fields provide the intelligence layer.
    """
    case_id: int
    progress: ProgressSummary
    steps: List[TrackedStep]

    # Intelligence layer (new in v2)
    summary: CaseSummary
    case_assessment: CaseAssessment
    notes: List[str]
    progress_message: str
