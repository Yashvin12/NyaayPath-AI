"""
NyaayPath — Legal Intake Classification Router

POST /api/intake/classify
  - Accepts a user message + optional existing data
  - Returns case classification, legal routing, and auto-filled fields

GET  /api/intake/case-types
  - Returns all 14 supported case type definitions with routing metadata
"""

import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

log = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/intake",
    tags=["Legal Intake Intelligence"],
)


# ---------------------------------------------------------------------------
# Request / Response Schemas
# ---------------------------------------------------------------------------

class ClassifyRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=5,
        max_length=5000,
        description="User's natural language description of their legal issue. Supports English and Hinglish.",
    )
    existing_data: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Previously collected intake fields. Fields with values will not be overwritten.",
    )


class AutoFilledFields(BaseModel):
    incident_summary: str = ""
    opposite_party: str = ""
    complainant_name: str = ""
    amount_involved: Any = ""
    incident_date: str = ""
    location: str = ""
    desired_resolution: str = ""
    available_documents: List[str] = Field(default_factory=list)


class ClassifyResponse(BaseModel):
    """Full classification and routing result."""
    case_type: str
    case_type_label: str
    legal_forum: str
    applicable_law: str
    recommended_template: str
    recommended_document_type: str
    workflow_type: str
    auto_filled_fields: AutoFilledFields
    missing_fields: List[str]
    follow_up_questions: List[str] = Field(default_factory=list)
    confidence_score: int = Field(ge=0, le=100)
    model_used: Optional[str] = None


class CaseTypeInfo(BaseModel):
    """Metadata for a single case type."""
    key: str
    label: str
    forum: str
    applicable_law: str
    template: str
    document_type: str
    workflow: str


class CaseTypesResponse(BaseModel):
    """All supported case types."""
    total: int
    case_types: List[CaseTypeInfo]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/classify", response_model=ClassifyResponse, summary="Classify Legal Intake")
def classify_intake(request: ClassifyRequest):
    """
    Analyse a user's legal issue description and return:
    - Case classification (1 of 14 legal domains)
    - Correct legal forum
    - Auto-extracted intake fields
    - Missing field indicators
    - Recommended document template and workflow
    """
    try:
        from app.services.legal_intake_classifier import classify_legal_intake

        result = classify_legal_intake(
            user_message=request.message,
            existing_data=request.existing_data,
        )

        return ClassifyResponse(
            case_type=result["case_type"],
            case_type_label=result["case_type_label"],
            legal_forum=result["legal_forum"],
            applicable_law=result["applicable_law"],
            recommended_template=result["recommended_template"],
            recommended_document_type=result["recommended_document_type"],
            workflow_type=result["workflow_type"],
            auto_filled_fields=AutoFilledFields(**result["auto_filled_fields"]),
            missing_fields=result["missing_fields"],
            follow_up_questions=result.get("follow_up_questions", []),
            confidence_score=result["confidence_score"],
            model_used=result.get("_model"),
        )

    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        log.exception("[classify] Unexpected error: %s", e)
        raise HTTPException(status_code=500, detail="Intake classification failed.")


@router.get("/case-types", response_model=CaseTypesResponse, summary="List All Case Types")
def list_case_types():
    """
    Returns all 14 supported legal case type definitions with routing metadata.
    Useful for frontend dropdowns, filters, and case type selection UIs.
    """
    from app.services.legal_intake_classifier import CASE_TYPES

    case_type_list = [
        CaseTypeInfo(
            key=key,
            label=meta["label"],
            forum=meta["forum"],
            applicable_law=meta["applicable_law"],
            template=meta["template"],
            document_type=meta["document_type"],
            workflow=meta["workflow"],
        )
        for key, meta in CASE_TYPES.items()
    ]

    return CaseTypesResponse(
        total=len(case_type_list),
        case_types=case_type_list,
    )
