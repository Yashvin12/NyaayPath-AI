"""
NyaayPath — Legal GPS Router

GET /api/procedure/{case_id}

Validates the case exists, delegates all business logic to the service
layer, and returns a strict Pydantic response. No logic lives here.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.case import Case
from app.schemas.procedure import ProcedureResponse
from app.services.procedure_service import build_procedure_plan

router = APIRouter(prefix="/api/procedure", tags=["procedure"])
log = logging.getLogger(__name__)


@router.get(
    "/{case_id}",
    response_model=ProcedureResponse,
    summary="Legal GPS — Get Procedure Plan for a Case",
    responses={
        200: {"description": "Procedure plan generated successfully."},
        404: {"description": "Case not found."},
        500: {"description": "Internal error while generating procedure plan."},
    },
)
def get_procedure_plan(
    case_id: int,
    db: Session = Depends(get_db),
) -> ProcedureResponse:
    """
    Returns a fully deterministic, case-specific legal procedure plan.

    - Jurisdiction is computed from claim_amount.
    - Urgency is computed from incident_date vs. today.
    - Steps and documents are universal for consumer commission filings.
    - No LLM calls. No static mocks. All logic is in procedure_service.py.
    """
    # 1. Fetch the case — 404 if it doesn't exist
    case = db.query(Case).filter(Case.id == case_id).first()
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Case with id={case_id} not found.",
        )

    # 2. Delegate to the pure service function
    try:
        plan = build_procedure_plan(case)
    except Exception as exc:
        log.error("Failed to build procedure plan for case_id=%s: %s", case_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate procedure plan. Please try again.",
        )

    # 3. Return validated Pydantic response
    return ProcedureResponse(**plan)
