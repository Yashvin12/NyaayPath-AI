"""
NyaayPath — Document Generation Router

POST /api/document/generate
  - Loads intake data from PostgreSQL Case record (primary source of truth).
  - Falls back to session memory if available.
  - Returns rendered text + base64 PDF.

GET /api/document/download/{case_id}
  - Same data path, returns raw PDF bytes for direct browser download.
"""

import json
import time
import logging
import base64
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Union
from sqlalchemy.orm import Session

from app.documents.generator import generate_legal_document, generate_ai_complaint_pdf
from app.db.database import get_db
from app.models.case import Case

log = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/document",
    tags=["Document Generation"],
)

TITLE_MAP = {
    "complaint":                   "Consumer Complaint",
    "legal_notice":                "Legal Notice (Consumer)",
    "police_complaint":            "Police Complaint / FIR",
    "cybercrime_complaint":        "Cyber Crime Complaint",
    "property_legal_notice":       "Property Legal Notice",
    "tenant_notice":               "Tenant Legal Notice",
    "eviction_notice":             "Eviction Notice",
    "salary_recovery_notice":      "Salary Recovery Legal Notice",
    "wrongful_termination_notice": "Wrongful Termination Legal Notice",
    "general_legal_notice":        "General Legal Notice",
}


# ---------------------------------------------------------------------------
# Workflow categories endpoint (used by frontend CaseType selector)
# ---------------------------------------------------------------------------
@router.get("/categories", summary="List All Case Type Workflows")
def list_workflow_categories():
    """
    Returns all 14 supported case type workflows with display metadata.
    Used by the frontend's 'Start Case' category selector grid.
    """
    from app.workflows.registry import list_all_workflows
    return {"categories": list_all_workflows()}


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
    annexures: List[str]
    prayer: List[str]
    verification: str

    # ── Legacy / backward-compat fields ─────────────────────────────────────
    facts: Optional[str] = None
    grounds: Optional[Union[str, List[str]]] = None
    relief: Optional[List[str]] = None

    model_used: Optional[str] = None

    # ── Pipeline metadata (new — optional, backward-compatible) ────────────
    _pipeline_meta: Optional[Dict[str, Any]] = None

    # ── Multilingual extension ───────────────────────────────────────────────
    # Optional Hindi summary of the complaint for the user (NOT a translation)
    # Document itself is always in English for court compatibility
    hindi_summary: Optional[str] = None


def _build_template_data_from_db(case: Case) -> tuple[dict, str]:
    """
    Primary path: read intake data persisted on the Case row in PostgreSQL.
    Falls back to the raw_data JSON blob if individual columns are empty.
    """
    # Try raw_data blob first (richest source)
    if case.raw_data:
        try:
            raw = case.raw_data if isinstance(case.raw_data, dict) else json.loads(case.raw_data)
            # Map raw intake field names -> template variable names
            amount = raw.get("amount", case.claim_amount or "")
            return {
                "complainant_name": raw.get("complainant_name", case.complainant_name or "").strip(),
                "complainant_address": raw.get("complainant_address", "").strip(),
                "company_name": raw.get("company_name", case.company_name or "").strip(),
                "company_address": raw.get("company_address", "").strip(),
                "product_category": raw.get("product_category", raw.get("product", case.category or "")).strip(),
                "amount": str(amount) if amount else "",
                "date_of_incident": raw.get("date_of_incident", case.incident_date or "").strip(),
                "problem_description": raw.get("problem_description", case.description or "").strip(),
                "evidence": raw.get("evidence", case.evidence or "").strip(),
                "relief_sought": raw.get("relief_sought", case.relief_sought or "").strip(),
                "jurisdiction": raw.get("jurisdiction", "DISTRICT").strip(),
                "state": raw.get("state_location", raw.get("state", case.location or "")).strip(),
            }, "db_raw"
        except (json.JSONDecodeError, AttributeError):
            pass  # Fall through to column-based approach

    # Fallback: use individual columns saved at case creation time
    return {
        "complainant_name": (case.complainant_name or "").strip(),
        "complainant_address": "",
        "company_name": (case.company_name or "").strip(),
        "company_address": "",
        "product_category": (case.category or "").strip(),
        "amount": str(case.claim_amount) if case.claim_amount else "",
        "date_of_incident": (case.incident_date or "").strip(),
        "problem_description": (case.description or "").strip(),
        "evidence": (case.evidence or "").strip(),
        "relief_sought": (case.relief_sought or "").strip(),
        "jurisdiction": "DISTRICT",
        "state": (case.location or "").strip(),
    }, "db_columns"


def _build_template_data_from_session(session_id: Optional[str], override_data: dict) -> tuple[dict, str]:
    """
    Legacy fallback: read intake_data from the in-memory LangGraph session.
    Used ONLY when a case_id is not available or the DB row has no usable data.
    """
    if session_id:
        try:
            from app.agent.session import get_session
            session = get_session(session_id)
            if session:
                intake = session.get("intake_data", {})
                if intake:
                    amount = intake.get("amount", "")
                    return {
                        "complainant_name": intake.get("complainant_name", "").strip(),
                        "complainant_address": intake.get("complainant_address", "").strip(),
                        "company_name": intake.get("company_name", intake.get("company", "")).strip(),
                        "company_address": intake.get("company_address", "").strip(),
                        "product_category": intake.get("product_category", intake.get("product", "")).strip(),
                        "amount": str(amount) if amount else "",
                        "date_of_incident": intake.get("date_of_incident", intake.get("incident_date", "")).strip(),
                        "problem_description": intake.get("problem_description", intake.get("description", "")).strip(),
                        "evidence": intake.get("evidence", "").strip(),
                        "relief_sought": intake.get("relief_sought", intake.get("relief", "")).strip(),
                        "jurisdiction": intake.get("jurisdiction", "DISTRICT").strip(),
                        "state": intake.get("state_location", intake.get("state", "")).strip(),
                    }, "session"
        except Exception:
            pass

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
def generate_document_endpoint(
    request: GenerateDocumentRequest,
    db: Session = Depends(get_db)
):
    """
    Generates a legal document.

    Data priority:
      1. PostgreSQL Case record  (primary — survives restarts)
      2. Active LangGraph session (fallback — volatile)
      3. Explicit data dict in request body (manual override)
    """
    log.info("[generate] Document generation triggered for case_id=%s doc_type=%s", request.case_id, request.doc_type)

    if request.doc_type not in TITLE_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid doc_type '{request.doc_type}'. Must be one of: {list(TITLE_MAP.keys())}",
        )

    # 1. Try the database first
    template_data, source = {}, "empty"
    try:
        case_id_int = int(request.case_id)
        case = db.query(Case).filter(Case.id == case_id_int).first()
        if case:
            template_data, source = _build_template_data_from_db(case)
            log.info("Document data loaded from DB for case %s (source: %s)", request.case_id, source)
    except (ValueError, TypeError):
        pass  # case_id isn't an integer, skip DB lookup

    # 2. If DB had no data, try session / manual override
    if not template_data.get("problem_description") and not template_data.get("company_name"):
        template_data, source = _build_template_data_from_session(request.session_id, request.data)
        log.info("Falling back to session/manual data (source: %s)", source)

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


@router.get("/download/{case_id}")
def download_document_endpoint(
    case_id: str,
    doc_type: str,
    session_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Downloads the legal document as a PDF file directly.

    Data priority:
      1. PostgreSQL Case record  (primary — survives restarts)
      2. Active LangGraph session (fallback — volatile)
    """
    log.info("[download] Generating document for case_id=%s doc_type=%s", case_id, doc_type)

    if doc_type not in TITLE_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid doc_type '{doc_type}'. Must be one of: {list(TITLE_MAP.keys())}",
        )

    # 1. Try the database first
    template_data, source = {}, "empty"
    try:
        case = db.query(Case).filter(Case.id == int(case_id)).first()
    except (ValueError, TypeError):
        case = None

    if not case:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    # ── SINGLE SOURCE OF TRUTH: Use draft_sections for AI complaint PDFs ───────
    # For doc_type='complaint', ALWAYS prefer the persisted AI draft.
    # This guarantees PDF == UI preview == saved draft (zero template re-run).
    if doc_type == "complaint" and case.draft_sections:
        log.info(
            "[download] Using persisted draft_sections for case %s (finalized_at=%s)",
            case_id, case.draft_finalized_at
        )
        try:
            result = generate_ai_complaint_pdf(case.draft_sections)
        except ValueError as e:
            log.error("[download] AI draft PDF generation failed: %s", e)
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            log.exception("[download] Unexpected error in AI draft PDF: %s", e)
            raise HTTPException(status_code=500, detail="PDF generation failed.")

        pdf_bytes = base64.b64decode(result["pdf_base64"])
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=complaint_case_{case_id}.pdf"}
        )

    # ── FALLBACK: Jinja2 template engine for non-AI document types ────────────
    # Used for: legal_notice, eviction_notice, police_complaint, etc.
    # Also used for 'complaint' type if no draft_sections exists yet.
    log.info(
        "[download] Using Jinja2 template engine for case %s doc_type=%s (no AI draft)",
        case_id, doc_type
    )
    template_data, source = _build_template_data_from_db(case)
    if not template_data.get("problem_description") and not template_data.get("company_name"):
        template_data, source = _build_template_data_from_session(session_id, {})

    try:
        result = generate_legal_document(doc_type, template_data)
    except ValueError as e:
        log.error("Template rendering failed: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        log.exception("Unexpected error generating document: %s", e)
        raise HTTPException(status_code=500, detail="Document generation failed.")

    pdf_bytes = base64.b64decode(result["pdf_base64"])
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={doc_type}_{case_id}.pdf"}
    )


# ---------------------------------------------------------------------------
# AI Complaint Draft Endpoint
# ---------------------------------------------------------------------------

class AiDraftRequest(BaseModel):
    case_id: str = Field(..., description="Case ID to load from the database")
    include_hindi_summary: bool = Field(
        default=False,
        description=(
            "When True, generates a plain-Hindi explanation of the complaint for the user. "
            "This is a SUMMARY, not a translation of the complaint. "
            "The complaint document itself always remains in English."
        ),
    )
    force_regenerate: bool = Field(
        default=False,
        description=(
            "When True, overrides any existing draft_sections and re-runs the full "
            "AI pipeline. Use this for the 'Regenerate Draft' action. "
            "Default False: if draft_sections already exists, it is returned immediately "
            "without re-running the pipeline (draft is a versioned legal artifact)."
        ),
    )


@router.get("/draft/{case_id}", summary="Fetch Persisted AI Draft (no re-generation)")
def get_persisted_draft(
    case_id: str,
    db: Session = Depends(get_db)
):
    """
    Returns the persisted draft_sections for a case WITHOUT re-running the AI pipeline.

    Used by the frontend on DocumentPreview load to avoid expensive 4-LLM regeneration
    when a valid draft already exists. If no draft is persisted, returns 404 so the
    frontend falls back to POST /ai-draft.

    Draft is treated as an immutable versioned legal artifact. Use POST /ai-draft
    with force_regenerate=true to create a new version.
    """
    try:
        case_id_int = int(case_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="case_id must be a valid integer.")

    case = db.query(Case).filter(Case.id == case_id_int).first()
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    if not case.draft_sections:
        raise HTTPException(
            status_code=404,
            detail="No persisted draft found for this case. Use POST /ai-draft to generate."
        )

    draft = case.draft_sections
    log.info("[get-draft] Returning persisted draft for case %s (finalized_at=%s)",
             case_id, case.draft_finalized_at)

    return AiDraftResponse(
        title=draft.get("title", ""),
        jurisdiction=draft.get("jurisdiction", ""),
        parties=AiDraftParties(
            complainant=draft.get("parties", {}).get("complainant", ""),
            opposite_party=draft.get("parties", {}).get("opposite_party", ""),
        ),
        facts_of_case=draft.get("facts_of_case", ""),
        details_of_dispute=draft.get("details_of_dispute", ""),
        pre_litigation_efforts=draft.get("pre_litigation_efforts", ""),
        cause_of_action=draft.get("cause_of_action", ""),
        jurisdiction_note=draft.get("jurisdiction_note", ""),
        annexures=draft.get("annexures", []),
        prayer=draft.get("prayer", []),
        verification=draft.get("verification", ""),
        facts=draft.get("facts_of_case", ""),
        grounds=draft.get("details_of_dispute", ""),
        relief=draft.get("prayer", []),
        model_used=draft.get("_model"),
    )


@router.post("/ai-draft", response_model=AiDraftResponse)
def ai_draft_complaint(
    request: AiDraftRequest,
    db: Session = Depends(get_db)
):
    """
    Uses the hybrid AI pipeline to generate a structured legal complaint draft.

    PERSISTENCE BEHAVIOUR (versioned legal artifact):
    - If case.draft_sections is already set AND force_regenerate=False (default):
      → Returns the existing persisted draft immediately. No LLM calls.
    - If case.draft_sections is None OR force_regenerate=True:
      → Runs the full 4-LLM pipeline, persists the result to draft_sections,
        sets draft_finalized_at = now().

    This ensures the PDF export always produces the same document as the UI preview.
    """
    from datetime import datetime as _dt

    # 1. Load case from DB
    try:
        case_id_int = int(request.case_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="case_id must be a valid integer.")

    case = db.query(Case).filter(Case.id == case_id_int).first()
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {request.case_id} not found.")

    # 2. Return persisted draft if available and not forcing regeneration
    if case.draft_sections and not request.force_regenerate:
        log.info(
            "[ai-draft] Returning persisted draft for case %s (finalized_at=%s)",
            request.case_id, case.draft_finalized_at
        )
        draft = case.draft_sections
        return AiDraftResponse(
            title=draft.get("title", ""),
            jurisdiction=draft.get("jurisdiction", ""),
            parties=AiDraftParties(
                complainant=draft.get("parties", {}).get("complainant", ""),
                opposite_party=draft.get("parties", {}).get("opposite_party", ""),
            ),
            facts_of_case=draft.get("facts_of_case", ""),
            details_of_dispute=draft.get("details_of_dispute", ""),
            pre_litigation_efforts=draft.get("pre_litigation_efforts", ""),
            cause_of_action=draft.get("cause_of_action", ""),
            jurisdiction_note=draft.get("jurisdiction_note", ""),
            annexures=draft.get("annexures", []),
            prayer=draft.get("prayer", []),
            verification=draft.get("verification", ""),
            facts=draft.get("facts_of_case", ""),
            grounds=draft.get("details_of_dispute", ""),
            relief=draft.get("prayer", []),
            model_used=draft.get("_model"),
            _pipeline_meta=draft.get("_pipeline_meta"),
        )

    # 3. Build the input dict for the AI pipeline
    # Merge individual columns + raw_data blob (raw_data takes precedence for richness)
    raw = case.raw_data if isinstance(case.raw_data, dict) else {}
    case_input = {
        "complainant_name": raw.get("complainant_name") or case.complainant_name or "",
        "company_name":     raw.get("company_name")     or case.company_name     or "",
        "claim_amount":     case.claim_amount,
        "incident_date":    raw.get("date_of_incident") or case.incident_date    or "",
        "location":         raw.get("state_location") or raw.get("state") or case.location or "",
        "problem_description": raw.get("problem_description") or case.description or "",
        "description":      case.description or "",
        "evidence":         raw.get("evidence")         or case.evidence         or "",
        "relief_sought":    raw.get("relief_sought")    or case.relief_sought    or "",
        # Category is critical — the pipeline locks vocabulary, forum, and law from it
        "category":         raw.get("case_type") or case.category or "CONSUMER_DISPUTE",
    }

    # 4. Run the AI pipeline
    try:
        from app.services.ai_complaint_service import generate_ai_complaint_draft, generate_hindi_case_summary
        draft = generate_ai_complaint_draft(case_input)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        log.exception("[ai-draft] Unexpected error: %s", e)
        raise HTTPException(status_code=500, detail="AI draft generation failed.")

    # 5. Persist draft_sections to DB (immutable versioned legal artifact)
    try:
        case.draft_sections = draft
        case.draft_finalized_at = _dt.utcnow()
        db.commit()
        log.info(
            "[ai-draft] draft_sections persisted for case %s (category=%s)",
            request.case_id, case_input.get("category")
        )
    except Exception as e:
        db.rollback()
        log.error("[ai-draft] Failed to persist draft_sections for case %s: %s", request.case_id, e)
        # Non-fatal: still return the draft to the user even if persistence fails

    # 6. Optionally generate a Hindi explanatory summary (NOT a translation)
    hindi_summary = None
    if request.include_hindi_summary:
        try:
            hindi_summary = generate_hindi_case_summary(draft, case_input)
        except Exception as e:
            log.warning("[ai-draft] Hindi summary generation failed (non-critical): %s", e)
            hindi_summary = None  # Graceful degradation — English draft is unaffected

    return AiDraftResponse(
        title=draft["title"],
        jurisdiction=draft["jurisdiction"],
        parties=AiDraftParties(
            complainant=draft["parties"]["complainant"],
            opposite_party=draft["parties"]["opposite_party"],
        ),
        # ── 8-section fields ─────────────────────────────────────────────
        facts_of_case=draft.get("facts_of_case", ""),
        details_of_dispute=draft.get("details_of_dispute", ""),
        pre_litigation_efforts=draft.get("pre_litigation_efforts", ""),
        cause_of_action=draft.get("cause_of_action", ""),
        jurisdiction_note=draft.get("jurisdiction_note", ""),
        annexures=draft.get("annexures", []),
        prayer=draft.get("prayer", []),
        verification=draft.get("verification", ""),
        # ── Legacy aliases ───────────────────────────────────────────────
        facts=draft.get("facts_of_case", ""),
        grounds=draft.get("details_of_dispute", ""),
        relief=draft.get("prayer", []),
        model_used=draft.get("_model"),
        _pipeline_meta=draft.get("_pipeline_meta"),
        hindi_summary=hindi_summary,
    )
