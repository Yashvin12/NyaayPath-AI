"""
NyaayPath — Procedure Tracking Router

Extends the existing Legal GPS with step-level progress persistence.

Routes:
  GET  /api/procedure/{case_id}/tracking  — Steps merged with DB status + progress
  POST /api/procedure/{case_id}/step      — Mark a step as completed/pending
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.case import Case
from app.schemas.procedure_tracking import (
    StepUpdateRequest,
    TrackingResponse,
    TrackedStep,
    CaseAssessment,
    CaseSummary,
)
from app.services.procedure_tracking_service import (
    get_steps_with_status,
    update_step_status,
    calculate_progress,
    validate_step_number,
    build_case_assessment,
    build_summary,
    build_notes,
    build_progress_message,
)

router = APIRouter(prefix="/api/procedure", tags=["procedure-tracking"])
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Shared dependency: fetch and validate the case
# ---------------------------------------------------------------------------
def _get_case_or_404(case_id: int, db: Session) -> Case:
    case = db.query(Case).filter(Case.id == case_id).first()
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Case with id={case_id} not found.",
        )
    return case


def _build_tracking_response(case: Case, steps: list[dict]) -> TrackingResponse:
    """
    Assemble the full enriched TrackingResponse.
    Calls all intelligence helpers — no logic lives here.
    """
    progress = calculate_progress(steps)
    assessment = build_case_assessment(case)
    summary = build_summary(case, assessment)
    notes = build_notes(case, assessment)
    progress_message = build_progress_message(progress)

    return TrackingResponse(
        case_id=case.id,
        progress=progress,
        steps=[TrackedStep(**s) for s in steps],
        summary=CaseSummary(**summary),
        case_assessment=CaseAssessment(**assessment),
        notes=notes,
        progress_message=progress_message,
    )



# ---------------------------------------------------------------------------
# GET /api/procedure/{case_id}/tracking
# ---------------------------------------------------------------------------
@router.get(
    "/{case_id}/tracking",
    response_model=TrackingResponse,
    summary="Get Steps with Live Tracking Status",
    responses={
        200: {"description": "Steps with current completion status and progress summary."},
        404: {"description": "Case not found."},
    },
)
def get_tracking(
    case_id: int,
    db: Session = Depends(get_db),
) -> TrackingResponse:
    """
    Returns all GPS steps merged with their persisted completion status.
    Steps with no DB entry default to 'pending'.
    """
    case = _get_case_or_404(case_id, db)

    try:
        steps = get_steps_with_status(case, db)
    except Exception as exc:
        log.error("Failed to fetch tracking for case_id=%s: %s", case_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve tracking data.",
        )

    return _build_tracking_response(case, steps)


# ---------------------------------------------------------------------------
# POST /api/procedure/{case_id}/step
# ---------------------------------------------------------------------------
@router.post(
    "/{case_id}/step",
    response_model=TrackingResponse,
    summary="Update Step Status (Mark Complete / Revert to Pending)",
    responses={
        200: {"description": "Step updated. Returns full updated step list with progress."},
        400: {"description": "Invalid step_number or status value."},
        404: {"description": "Case not found."},
    },
)
def update_step(
    case_id: int,
    body: StepUpdateRequest,
    db: Session = Depends(get_db),
) -> TrackingResponse:
    """
    Upserts the status of a single step for the given case.
    Returns the complete, updated step list with recalculated progress.
    """
    case = _get_case_or_404(case_id, db)

    # Validate the step number is within the procedure's defined range
    if not validate_step_number(body.step_number, case):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"step_number={body.step_number} is not valid for case_id={case_id}. "
                   "Check the procedure plan for valid step numbers.",
        )

    try:
        updated_steps = update_step_status(
            case=case,
            step_number=body.step_number,
            new_status=body.status,
            db=db,
        )
    except Exception as exc:
        log.error("Failed to update step %s for case_id=%s: %s", body.step_number, case_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update step status.",
        )

    return _build_tracking_response(case, updated_steps)
