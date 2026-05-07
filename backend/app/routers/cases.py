from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional, List
import logging

from app.db.database import get_db
from app.models.case import Case
from app.models.user import User
from app.utils.deps import get_current_user, get_optional_user
from app.schemas.case import CaseCreate, CaseResponse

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
