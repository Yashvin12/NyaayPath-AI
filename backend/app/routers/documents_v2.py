import logging
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from pydantic import BaseModel

from app.drafting.drafting_engine_v2 import generate_document_v2
from app.documents.generator import extract_case_data, generate_pdf_base64
from app.drafting.vocabulary_firewall import ContaminationError

router = APIRouter(
    prefix="/documents/v2",
    tags=["documents_v2"]
)

log = logging.getLogger("documents_v2_router")

import json
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.case import Case

class DraftRequestV2(BaseModel):
    case_id: str
    doc_type: Optional[str] = None
    session_id: Optional[str] = None
    data: Optional[dict] = None

@router.post("/generate")
async def generate_draft_v2(request: DraftRequestV2, db: Session = Depends(get_db)):
    """
    v2 Deterministic Generation Endpoint.
    Uses strict classification, vocabulary firewalls, and isolated template trees.
    """
    log.info(f"Incoming v2 generation request for case: {request.case_id}")
    
    try:
        case = db.query(Case).filter(Case.id == request.case_id).first()
        if not case:
            raise HTTPException(status_code=404, detail="Case not found")
            
        case_data = extract_case_data(case)

        result = generate_document_v2(case_data)
        
        pdf_base64 = generate_pdf_base64(result["content"])

        # Return format matching v1 expectations
        return {
            "id": f"v2_{request.case_id}",
            "type": request.doc_type or "complaint",
            "title": "Generated Legal Document (v2)",
            "status": "generated",
            "content": result["content"],
            "pdf_base64": pdf_base64,
            "source": "db",
            "case_strength": "Unknown"
        }
    except ContaminationError as ce:
        log.error(f"Contamination error: {ce.violations}")
        raise HTTPException(status_code=400, detail={
            "error": "Contamination Error: Blocked terms detected.",
            "violations": ce.violations
        })
    except ValueError as ve:
        log.error(f"Validation error: {str(ve)}")
        raise HTTPException(status_code=400, detail={"error": f"Validation Error: {str(ve)}"})
    except Exception as e:
        log.error(f"Generation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
