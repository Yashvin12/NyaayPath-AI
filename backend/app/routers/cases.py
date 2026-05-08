from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional, List
import logging

from app.db.database import get_db
from app.models.case import Case
from app.models.user import User
from app.utils.deps import get_current_user, get_optional_user
from app.schemas.case import CaseCreate, CaseResponse, CaseUpdate

router = APIRouter(prefix="/api/cases", tags=["cases"])
logger = logging.getLogger(__name__)

@router.post("/", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
def submit_intake_case(
    case_data: CaseCreate, 
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    try:
        # 1. Initialize case without user_id
        new_case = Case(**case_data.model_dump())
        
        # 2. Explicitly link user ID
        if current_user:
            new_case.user_id = current_user.id
            
        # 3. Save to database
        db.add(new_case)
        db.commit()
        
        # 4. Refresh to pull ID and created_at from Postgres
        db.refresh(new_case)
        
        return new_case
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to insert case: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred while saving the case."
        )

@router.get("/", response_model=List[CaseResponse])
def get_user_cases(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all cases belonging to the authenticated user."""
    cases = db.query(Case).filter(Case.user_id == current_user.id).order_by(Case.created_at.desc()).all()
    return cases


@router.get("/{case_id}", response_model=CaseResponse)
def get_case(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a single case by ID. Validates ownership."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")
    if case.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this case.")
    return case


@router.patch("/{case_id}", response_model=CaseResponse)
def update_case(
    case_id: int,
    body: CaseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Partially update an existing case in-place.

    Only the fields present in the request body are updated.
    Preserves all existing fields — no data is erased unless explicitly overwritten.
    Updates the raw_data blob so that ai_complaint_service.py picks up the
    new values on the next document generation request.

    Ownership is validated — a 403 is returned if the case belongs to another user.
    """
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")
    if case.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this case.")

    # Build a dict of only the fields that were actually provided in the request
    updates = body.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided to update.",
        )

    # ── Apply updates to the ORM object ──────────────────────────────────────
    field_map = {
        "complainant_name": "complainant_name",
        "company_name":     "company_name",
        "description":      "description",
        "claim_amount":     "claim_amount",
        "incident_date":    "incident_date",
        "location":         "location",
        "relief_sought":    "relief_sought",
        "evidence":         "evidence",
        "category":         "category",
    }

    for payload_field, db_field in field_map.items():
        if payload_field in updates:
            setattr(case, db_field, updates[payload_field])

    # ── Auto-derive title if company or relief changed ────────────────────────
    company = case.company_name or "Unknown"
    relief  = case.relief_sought or "Dispute"
    case.title = f"{company} — {relief}"

    # ── Merge raw_data blob (document generation source of truth) ─────────────
    # raw_data is a JSON column that ai_complaint_service.py reads directly.
    # We merge — never replace — so classification metadata is preserved.
    existing_raw = case.raw_data or {}
    raw_field_map = {
        "complainant_name": "complainant_name",
        "company_name":     "company_name",
        "description":      "problem_description",
        "claim_amount":     "amount",
        "incident_date":    "date_of_incident",
        "location":         "state_location",
        "relief_sought":    "relief_sought",
        "evidence":         "evidence",
        "category":         "case_type",
    }
    for payload_field, raw_key in raw_field_map.items():
        if payload_field in updates:
            existing_raw[raw_key] = updates[payload_field]

    # Force SQLAlchemy to detect the JSON column mutation
    import copy
    case.raw_data = copy.deepcopy(existing_raw)

    try:
        db.commit()
        db.refresh(case)
        logger.info("Case %s updated by user %s — fields: %s", case_id, current_user.id, list(updates.keys()))
        return case
    except Exception as e:
        db.rollback()
        logger.error("Failed to update case %s: %s", case_id, e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred while updating the case.",
        )


@router.delete("/{case_id}", status_code=status.HTTP_200_OK)
def delete_case(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a specific case. Ensures the user owns the case."""
    case = db.query(Case).filter(Case.id == case_id).first()
    
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")
        
    if case.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this case.")
        
    try:
        db.delete(case)
        db.commit()
        return {"message": "Case deleted successfully"}
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete case {case_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred while deleting the case."
        )


@router.post("/", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
def submit_intake_case(
    case_data: CaseCreate, 
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    try:
        # 1. Initialize case without user_id
        new_case = Case(**case_data.model_dump())
        
        # 2. Explicitly link user ID
        if current_user:
            new_case.user_id = current_user.id
            
        # 3. Save to database
        db.add(new_case)
        db.commit()
        
        # 4. Refresh to pull ID and created_at from Postgres
        db.refresh(new_case)
        
        return new_case
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to insert case: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred while saving the case."
        )

@router.get("/", response_model=List[CaseResponse])
def get_user_cases(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all cases belonging to the authenticated user."""
    cases = db.query(Case).filter(Case.user_id == current_user.id).order_by(Case.created_at.desc()).all()
    return cases


@router.delete("/{case_id}", status_code=status.HTTP_200_OK)
def delete_case(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a specific case. Ensures the user owns the case."""
    case = db.query(Case).filter(Case.id == case_id).first()
    
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")
        
    if case.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this case.")
        
    try:
        db.delete(case)
        db.commit()
        return {"message": "Case deleted successfully"}
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete case {case_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred while deleting the case."
        )
