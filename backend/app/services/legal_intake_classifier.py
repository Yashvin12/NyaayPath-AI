"""
NyaayPath — Legal Intake Intelligence Engine

A deterministic + LLM-powered classification layer that sits BEFORE
document generation. Analyses the user's natural language description
and produces a structured JSON routing decision.

Responsibilities:
  1. Classify the legal domain (14 categories)
  2. Determine the correct legal forum
  3. Auto-extract 8 core intake fields from natural language
  4. Detect missing fields and generate follow-up questions
  5. Route to the correct legal workflow and document template
  6. Support Hinglish + English mixed input

This service is STATELESS — it processes one message and returns the
classification. It does NOT manage sessions or conversations.

Usage:
    from app.services.legal_intake_classifier import classify_legal_intake
    result = classify_legal_intake(user_message, existing_data={})
"""

import json
import logging
import re
from typing import Optional

from app.utils.llm import generate_response

log = logging.getLogger("legal_intake")


# ---------------------------------------------------------------------------
# Case type definitions
# ---------------------------------------------------------------------------
CASE_TYPES = {
    "CONSUMER_DISPUTE": {
        "label": "Consumer Dispute",
        "forum": "Consumer Disputes Redressal Commission",
        "applicable_law": "Consumer Protection Act, 2019",
        "template": "consumer_complaint",
        "document_type": "Consumer Complaint",
        "workflow": "consumer_complaint_flow",
    },
    "PROPERTY_DISPUTE": {
        "label": "Property Dispute",
        "forum": "Civil Court / Revenue Court",
        "applicable_law": "Transfer of Property Act, 1882; Registration Act, 1908; RERA 2016",
        "template": "civil_property_dispute",
        "document_type": "Civil Suit / Legal Notice",
        "workflow": "property_dispute_flow",
    },
    "FAMILY_SUCCESSION": {
        "label": "Family & Succession",
        "forum": "Family Court / Civil Court",
        "applicable_law": "Hindu Succession Act, 1956; Indian Succession Act, 1925; Family Courts Act, 1984",
        "template": "family_succession",
        "document_type": "Succession Petition / Legal Notice",
        "workflow": "family_succession_flow",
    },
    "EMPLOYMENT_LABOUR": {
        "label": "Employment & Labour",
        "forum": "Labour Court / Industrial Tribunal",
        "applicable_law": "Industrial Disputes Act, 1947; Payment of Wages Act, 1936; Shops and Establishments Act",
        "template": "employment_complaint",
        "document_type": "Labour Complaint / Legal Notice",
        "workflow": "employment_dispute_flow",
    },
    "CRIMINAL_SCAM_FRAUD": {
        "label": "Criminal Fraud / Scam",
        "forum": "Police Station / Cyber Cell / Magistrate Court",
        "applicable_law": "Indian Penal Code, 1860 (S.420, S.406); IT Act, 2000",
        "template": "cyber_fraud_complaint",
        "document_type": "FIR / Criminal Complaint",
        "workflow": "criminal_complaint_flow",
    },
    "CONTRACT_TORT": {
        "label": "Contract & Tort",
        "forum": "Civil Court",
        "applicable_law": "Indian Contract Act, 1872; Specific Relief Act, 1963",
        "template": "civil_breach_contract",
        "document_type": "Civil Suit / Legal Notice",
        "workflow": "contract_dispute_flow",
    },
    "TENANCY_RENTAL": {
        "label": "Tenancy & Rental",
        "forum": "Rent Controller / Civil Court",
        "applicable_law": "State Rent Control Acts; Transfer of Property Act, 1882",
        "template": "tenancy_dispute",
        "document_type": "Eviction Notice / Rent Tribunal Petition",
        "workflow": "tenancy_dispute_flow",
    },
    "GOVERNMENT_PUBLIC_RIGHTS": {
        "label": "Government & Public Rights",
        "forum": "High Court / Administrative Tribunal / Lokpal",
        "applicable_law": "RTI Act, 2005; Writ Jurisdiction under Article 226/32",
        "template": "rti_writ_petition",
        "document_type": "RTI Application / Writ Petition",
        "workflow": "public_rights_flow",
    },
    "CYBERCRIME": {
        "label": "Cybercrime",
        "forum": "Cyber Crime Cell / Magistrate Court",
        "applicable_law": "Information Technology Act, 2000; IPC S.66, S.67",
        "template": "cybercrime_complaint",
        "document_type": "Cyber Crime Complaint / FIR",
        "workflow": "cybercrime_flow",
    },
    "BANKING_FINANCIAL": {
        "label": "Banking & Financial",
        "forum": "Banking Ombudsman / DRT / Consumer Commission",
        "applicable_law": "Banking Regulation Act, 1949; RBI Ombudsman Scheme; SARFAESI Act, 2002",
        "template": "banking_complaint",
        "document_type": "Banking Ombudsman Complaint / Consumer Complaint",
        "workflow": "banking_dispute_flow",
    },
    "INSURANCE_DISPUTE": {
        "label": "Insurance Dispute",
        "forum": "Insurance Ombudsman / Consumer Commission",
        "applicable_law": "Insurance Act, 1938; IRDAI Regulations; Consumer Protection Act, 2019",
        "template": "insurance_complaint",
        "document_type": "Insurance Ombudsman Complaint / Consumer Complaint",
        "workflow": "insurance_dispute_flow",
    },
    "EDUCATION_DISPUTE": {
        "label": "Education Dispute",
        "forum": "Consumer Commission / University Tribunal / High Court",
        "applicable_law": "UGC Act, 1956; Consumer Protection Act, 2019; Right to Education Act, 2009",
        "template": "education_complaint",
        "document_type": "Complaint / Legal Notice",
        "workflow": "education_dispute_flow",
    },
    "MEDICAL_NEGLIGENCE": {
        "label": "Medical Negligence",
        "forum": "Consumer Commission / Medical Council / Civil Court",
        "applicable_law": "Consumer Protection Act, 2019; Indian Medical Council Act, 1956; IPC S.304A",
        "template": "medical_negligence_complaint",
        "document_type": "Consumer Complaint / Medical Council Complaint",
        "workflow": "medical_negligence_flow",
    },
    "OTHER": {
        "label": "Other / Unclassified",
        "forum": "Civil Court (general)",
        "applicable_law": "Code of Civil Procedure, 1908",
        "template": "general_legal_notice",
        "document_type": "Legal Notice",
        "workflow": "general_dispute_flow",
    },
}

# Ordered list of valid case types for the LLM
_VALID_CASE_TYPES = list(CASE_TYPES.keys())


# ---------------------------------------------------------------------------
# Classification prompt
# ---------------------------------------------------------------------------
_CLASSIFICATION_PROMPT = """You are the Legal Intake Intelligence Engine for NyaayPath AI — an Indian legal technology platform.

You are NOT a chatbot. You are a highly experienced Indian legal intake officer.

YOUR TASK:
1. Read the user's message carefully
2. Classify the legal domain
3. Extract all available structured information
4. Identify what is missing
5. Return a strict JSON output

═══════════════════════════════════════
USER'S MESSAGE:
"{user_message}"

EXISTING DATA ALREADY COLLECTED (may be empty):
{existing_data_json}
═══════════════════════════════════════

STEP 1 — LEGAL CASE CLASSIFICATION
Classify into exactly ONE of these categories:
{case_type_list}

Apply these rules for ambiguous cases:
- Defective product / bad service from a company → CONSUMER_DISPUTE
- Online fraud / hacking / data theft → CYBERCRIME
- Cheating / money scam / phishing → CRIMINAL_SCAM_FRAUD
- Bank account frozen / loan fraud / UPI fraud → BANKING_FINANCIAL
- Insurance claim rejected → INSURANCE_DISPUTE
- Hospital overcharge / wrong treatment → MEDICAL_NEGLIGENCE
- College fee refusal / fake university → EDUCATION_DISPUTE
- Landlord-tenant fight / rental deposit → TENANCY_RENTAL
- Builder delayed flat / RERA violation → PROPERTY_DISPUTE
- Salary not paid / wrongful termination → EMPLOYMENT_LABOUR
- Government corruption / RTI needed → GOVERNMENT_PUBLIC_RIGHTS
- Inheritance / family property division → FAMILY_SUCCESSION
- Contract breach / business deal gone wrong → CONTRACT_TORT

STEP 2 — AUTO-EXTRACT 8 CORE FIELDS
Extract these from the user's natural language. If information is present, extract it.
If NOT present, leave the field as empty string "".

Fields:
- incident_summary: Brief description of what happened (rewrite in clear English)
- opposite_party: Name of company / person / entity the user is complaining against
- complainant_name: The user's own name (if mentioned)
- amount_involved: Numeric amount in rupees (extract as number, e.g. 85000 not "₹85,000")
- incident_date: Date or approximate period (e.g. "2025-01-15" or "January 2025")
- location: City or state mentioned
- desired_resolution: What the user wants (refund, replacement, compensation, FIR, etc.)
- available_documents: List of evidence/documents mentioned (as string array)

AUTO-FILL RULES:
- "I bought X for ₹85,000" → amount_involved = 85000
- "from Apple in Pune" → opposite_party = "Apple", location = "Pune"
- "want refund" → desired_resolution = "Refund"
- "I have the bill and screenshots" → available_documents = ["Bill/Invoice", "Screenshots"]
- Handle Hinglish: "mera phone kharab hai" → incident_summary = "Phone is defective"

STEP 3 — DETECT MISSING FIELDS
List ONLY fields that are CRITICAL and MISSING. Do not list optional fields.
Critical fields: incident_summary, opposite_party, amount_involved, location

STEP 4 — RETURN STRICT JSON
Return ONLY valid JSON. No markdown fences. No explanations.

{{
  "case_type": "<one of the valid categories>",
  "legal_forum": "<appropriate forum>",
  "applicable_law": "<primary applicable law>",
  "recommended_template": "<template name>",
  "recommended_document_type": "<document type>",
  "workflow_type": "<workflow identifier>",
  "auto_filled_fields": {{
    "incident_summary": "",
    "opposite_party": "",
    "complainant_name": "",
    "amount_involved": "",
    "incident_date": "",
    "location": "",
    "desired_resolution": "",
    "available_documents": []
  }},
  "missing_fields": ["<field_name_1>", "<field_name_2>"],
  "follow_up_questions": ["<concise question for missing field 1>"],
  "confidence_score": <0-100>
}}
"""


# ---------------------------------------------------------------------------
# JSON extractor
# ---------------------------------------------------------------------------
def _extract_json(raw: str) -> dict:
    """Parse LLM output as JSON, stripping markdown fences if present."""
    cleaned = re.sub(r"```(?:json)?", "", raw).replace("```", "").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise


# ---------------------------------------------------------------------------
# Validation & normalisation
# ---------------------------------------------------------------------------
def _normalise_result(result: dict) -> dict:
    """
    Validate and normalise the LLM classification result.
    Ensures case_type is valid, fills in routing metadata from CASE_TYPES
    lookup, and cleans up auto_filled_fields.
    """
    # Validate case_type
    case_type = result.get("case_type", "OTHER").upper().replace(" ", "_")
    if case_type not in CASE_TYPES:
        log.warning("[Intake] LLM returned unknown case_type '%s', falling back to OTHER", case_type)
        case_type = "OTHER"

    routing = CASE_TYPES[case_type]

    # Ensure auto_filled_fields is a dict
    auto_filled = result.get("auto_filled_fields", {})
    if not isinstance(auto_filled, dict):
        auto_filled = {}

    # Clean amount — extract numeric value
    amount_raw = auto_filled.get("amount_involved", "")
    if amount_raw:
        try:
            cleaned_amount = re.sub(r"[^0-9.]", "", str(amount_raw))
            auto_filled["amount_involved"] = float(cleaned_amount) if cleaned_amount else ""
        except (ValueError, TypeError):
            auto_filled["amount_involved"] = ""

    # Ensure available_documents is a list
    docs = auto_filled.get("available_documents", [])
    if isinstance(docs, str):
        auto_filled["available_documents"] = [d.strip() for d in docs.split(",") if d.strip()]
    elif not isinstance(docs, list):
        auto_filled["available_documents"] = []

    # Ensure missing_fields is a list
    missing = result.get("missing_fields", [])
    if not isinstance(missing, list):
        missing = []

    # Ensure follow_up_questions is a list
    questions = result.get("follow_up_questions", [])
    if not isinstance(questions, list):
        questions = []

    # Clamp confidence
    confidence = result.get("confidence_score", 50)
    try:
        confidence = max(0, min(100, int(confidence)))
    except (ValueError, TypeError):
        confidence = 50

    return {
        "case_type": case_type,
        "case_type_label": routing["label"],
        "legal_forum": result.get("legal_forum") or routing["forum"],
        "applicable_law": result.get("applicable_law") or routing["applicable_law"],
        "recommended_template": result.get("recommended_template") or routing["template"],
        "recommended_document_type": result.get("recommended_document_type") or routing["document_type"],
        "workflow_type": result.get("workflow_type") or routing["workflow"],
        "auto_filled_fields": auto_filled,
        "missing_fields": missing,
        "follow_up_questions": questions,
        "confidence_score": confidence,
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def classify_legal_intake(
    user_message: str,
    existing_data: Optional[dict] = None,
) -> dict:
    """
    Classify a user's legal issue and extract structured intake data.

    Args:
        user_message: The user's natural language description of their problem.
                      Supports English and Hinglish mixed input.
        existing_data: Optional dict of previously collected intake fields.
                       Used to avoid re-asking for information already provided.

    Returns:
        dict with keys:
            case_type, case_type_label, legal_forum, applicable_law,
            recommended_template, recommended_document_type, workflow_type,
            auto_filled_fields, missing_fields, follow_up_questions,
            confidence_score, _model

    Raises:
        RuntimeError: If both LLM providers fail.
    """
    existing = existing_data or {}
    existing_json = json.dumps(existing, indent=2, ensure_ascii=False) if existing else "{}"

    prompt = _CLASSIFICATION_PROMPT.format(
        user_message=user_message,
        existing_data_json=existing_json,
        case_type_list="\n".join(f"  - {ct}" for ct in _VALID_CASE_TYPES),
    )

    log.info("[Intake] Classifying legal intake for message: '%s...'", user_message[:80])

    try:
        llm_result = generate_response(prompt)
        raw_text = llm_result.get("text", "")
        model_used = llm_result.get("model", "unknown")
        log.info("[Intake] Classification received from model: %s", model_used)

        parsed = _extract_json(raw_text)
        normalised = _normalise_result(parsed)
        normalised["_model"] = model_used

        # Merge auto-filled data with existing data (existing takes precedence)
        auto_filled = normalised["auto_filled_fields"]
        for key, value in existing.items():
            if value:  # Only keep non-empty existing values
                auto_filled[key] = value

        # Recalculate missing fields after merge
        critical_fields = ["incident_summary", "opposite_party", "amount_involved", "location"]
        normalised["missing_fields"] = [
            f for f in critical_fields
            if not auto_filled.get(f)
        ]

        log.info(
            "[Intake] Classified as %s (confidence: %d%%), missing: %s",
            normalised["case_type"],
            normalised["confidence_score"],
            normalised["missing_fields"],
        )

        return normalised

    except json.JSONDecodeError as e:
        log.error("[Intake] Failed to parse LLM classification JSON: %s", e)
        raise RuntimeError("Classification engine returned malformed response. Please try again.")
    except Exception as e:
        log.error("[Intake] Classification failed: %s", e)
        raise


def get_case_type_metadata(case_type: str) -> dict:
    """
    Get the full routing metadata for a case type.

    Args:
        case_type: One of the 14 valid case type identifiers.

    Returns:
        dict with label, forum, applicable_law, template, document_type, workflow.
    """
    return CASE_TYPES.get(case_type.upper(), CASE_TYPES["OTHER"])
