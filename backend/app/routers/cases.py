from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import logging

from app.db.database import get_db
from app.models.case import Case, CaseStatus
from app.models.user import User
from app.utils.deps import get_current_user, get_optional_user

router = APIRouter(prefix="/api/cases", tags=["cases"])
logger = logging.getLogger(__name__)

class CaseCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=10)
    incident_date: str
    claim_amount: float = Field(..., gt=0)
    category: str
    status: Optional[CaseStatus] = CaseStatus.in_progress
    session_id: Optional[str] = None # Support anonymous sessions

class CaseResponse(CaseCreate):
    id: int
    created_at: datetime
    user_id: Optional[int]

    class Config:
        from_attributes = True

@router.post("/", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
def submit_intake_case(
    case_data: CaseCreate, 
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    try:
        case_dict = case_data.model_dump()
        if current_user:
            case_dict["user_id"] = current_user.id
            
        new_case = Case(**case_dict)
        db.add(new_case)
        db.commit()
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

