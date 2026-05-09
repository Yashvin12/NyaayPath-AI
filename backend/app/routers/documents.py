"""
NyaayPath — Document Generation Router

POST /api/document/generate
  - If session_id is provided, pulls intake_data from the live agent session.
  - Falls back to the `data` dict in the request body.
  - Returns rendered text + base64 PDF.
"""

import time
import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from app.documents.generator import generate_legal_document

log = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/document",
    tags=["Document Generation"],
)

TITLE_MAP = {
    "complaint": "Consumer Complaint",
    "legal_notice": "Legal Notice",
}


class GenerateDocumentRequest(BaseModel):
    case_id: str = Field(..., description="Case ID (used as reference / filename)")
    doc_type: str = Field(
        ...,
        description="Template to render: 'complaint' or 'legal_notice'",
    )
    session_id: Optional[str] = Field(
        default=None,
        description="Active chat session ID. If provided, intake data is fetched automatically.",
    )
    # Manual override — used when no session_id is provided
    data: dict = Field(
        default_factory=dict,
        description="Explicit template variables (used only if session_id is absent).",
    )


class GenerateDocumentResponse(BaseModel):
    id: str
    type: str
    title: str
    status: str
    content: str
    pdf_base64: str
    source: str  # "session" | "manual" | "empty"
    case_strength: Optional[str] = None


class AiDraftParties(BaseModel):
    complainant: str
    opposite_party: str


class AiDraftResponse(BaseModel):
    """Full 8-section legal complaint response (CPA 2019)."""
    model_config = {"protected_namespaces": ()}
    # Core identifiers
    title: str
    jurisdiction: str
    parties: AiDraftParties

    # ── 8 mandatory complaint sections ──────────────────────────────────────
    facts_of_case: str
    details_of_dispute: str
    pre_litigation_efforts: str
    cause_of_action: str
    jurisdiction_note: str
    annexures: list[str]
    prayer: list[str]
    verification: str

    # ── Legacy / backward-compat fields ─────────────────────────────────────
    facts: Optional[str] = None
    grounds: Optional[list[str]] = None
    relief: Optional[list[str]] = None

    model_used: Optional[str] = None

    # ── Multilingual extension ───────────────────────────────────────────────
    hindi_summary: Optional[str] = None


def _build_template_data(session_id: Optional[str], override_data: dict) -> tuple[dict, str]:
    """
    Pull intake_data from the in-memory session if session_id is given,
    otherwise fall back to override_data.

    Returns (template_data_dict, source_label).
    """
    if session_id:
        from app.agent.session import get_session

        session = get_session(session_id)
        if session is None:
            log.warning("session_id '%s' not found in session store.", session_id)
            # Fall through to override_data
        else:
            intake = session.get("intake_data", {})
            if intake:
                log.info(
                    "Document populated from session '%s' with %d fields.",
                    session_id,
                    len(intake),
                )
                return _map_intake_to_template(intake), "session"
            log.warning(
                "Session '%s' exists but intake_data is empty — falling back to override.",
                session_id,
            )

    if override_data:
        return override_data, "manual"

    return {}, "empty"


def _map_intake_to_template(intake: dict) -> dict:
    """
    Map LangGraph intake_data field names → Jinja2 template variable names.
    Leaves missing fields empty to allow the generator to hide them cleanly.
    """
    amount = intake.get("amount", "")
    return {
        # Core identifiers
        "complainant_name": intake.get("complainant_name", "").strip(),
        "complainant_address": intake.get("complainant_address", "").strip(),
        # Company
        "company_name": intake.get("company_name", intake.get("company", "")).strip(),
        "company_address": intake.get("company_address", "").strip(),
        # Case facts
        "product_category": intake.get(
            "product_category", intake.get("product", "")
        ).strip(),
        "amount": str(amount) if amount else "",
        "date_of_incident": intake.get(
            "date_of_incident", intake.get("incident_date", "")
        ).strip(),
        "problem_description": intake.get(
            "problem_description", intake.get("description", "")
        ).strip(),
        "evidence": intake.get("evidence", "").strip(),
        "relief_sought": intake.get(
            "relief_sought", intake.get("relief", "")
        ).strip(),
        # Jurisdiction — derived by the agent if available
        "jurisdiction": intake.get("jurisdiction", "DISTRICT").strip(),
        "state": intake.get(
            "state_location", intake.get("state", "")
        ).strip(),
    }


@router.post("/generate", response_model=GenerateDocumentResponse)
def generate_document_endpoint(request: GenerateDocumentRequest):
    """
    Generates a legal document from real intake data.

    Priority order for template data:
      1. session_id → pulls intake_data from active LangGraph session
      2. data dict  → explicit key-value pairs in request body
      3. empty      → template renders with placeholder brackets
    """
    if request.doc_type not in TITLE_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid doc_type '{request.doc_type}'. Must be one of: {list(TITLE_MAP.keys())}",
        )

    template_data, source = _build_template_data(request.session_id, request.data)

    # Strict Validation (only if it's from a live session; empty overrides are allowed for frontend empty preview)
    if source == "session":
        missing = []
        if not template_data.get("complainant_name"): missing.append("complainant_name")
        if not template_data.get("company_name"): missing.append("company_name")
        if not template_data.get("problem_description"): missing.append("problem_description")
        
        if missing:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot generate document. Missing critical fields from intake: {', '.join(missing)}"
            )

    try:
        result = generate_legal_document(request.doc_type, template_data)
    except ValueError as e:
        log.error("Template rendering failed: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        log.exception("Unexpected error generating document: %s", e)
        raise HTTPException(status_code=500, detail="Document generation failed.")

    return GenerateDocumentResponse(
        id=f"doc_{int(time.time())}",
        type=request.doc_type,
        title=TITLE_MAP[request.doc_type],
        status="generated",
        content=result["text"],
        pdf_base64=result["pdf_base64"],
        source=source,
        case_strength=result.get("case_strength", "Weak")
    )
