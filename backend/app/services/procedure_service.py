"""
NyaayPath — Legal GPS Service Layer (v2)

Upgraded to a deterministic legal execution engine:
  - Case Assessment Layer (limitation, maintainability, recommendation)
  - Personalized step descriptions (court name, location, claim amount)
  - Enriched steps (why, tip, action_required)
  - Contextual user notes

No LLM calls. All output derived from Case data.
"""

from datetime import datetime, timedelta
from typing import Any

# ---------------------------------------------------------------------------
# Constants — no magic numbers
# ---------------------------------------------------------------------------
LIMITATION_DAYS = 730           # CPA 2019 S.69: 2-year filing window
NEAR_LIMIT_THRESHOLD = 600      # Days after which urgency is "near_limit"
HIGH_URGENCY_THRESHOLD = 600    # Same threshold — maps to urgency "high"
MEDIUM_URGENCY_THRESHOLD = 300

DISTRICT_LIMIT = 5_000_000      # ≤ ₹50 lakh  → District Commission (S.34)
STATE_LIMIT = 20_000_000        # ≤ ₹2 crore  → State Commission (S.35)


# ---------------------------------------------------------------------------
# Court fee lookup (Consumer Protection Rules, 2020)
# ---------------------------------------------------------------------------
_COURT_FEE_TABLE = [
    (500_000,    "₹200"),
    (1_000_000,  "₹400"),
    (2_000_000,  "₹1,000"),
    (5_000_000,  "₹2,000"),
    (10_000_000, "₹4,000"),
    (20_000_000, "₹5,000"),
]
_NCDRC_FEE = "₹5,000 + ₹2,500 per additional crore (max ₹50,000)"


def _resolve_court_fee(claim_amount: float) -> str:
    for upper_limit, fee in _COURT_FEE_TABLE:
        if claim_amount <= upper_limit:
            return fee
    return _NCDRC_FEE


# ---------------------------------------------------------------------------
# Helper: Jurisdiction
# ---------------------------------------------------------------------------
def _resolve_jurisdiction(claim_amount: float) -> dict[str, str]:
    fee = _resolve_court_fee(claim_amount)
    if claim_amount <= DISTRICT_LIMIT:
        return {
            "court": "District Consumer Disputes Redressal Commission",
            "level": "district",
            "reason": f"Claim amount ₹{claim_amount:,.0f} is within the ₹50 lakh District Commission limit (S.34 CPA 2019).",
            "court_fee": fee,
        }
    elif claim_amount <= STATE_LIMIT:
        return {
            "court": "State Consumer Disputes Redressal Commission",
            "level": "state",
            "reason": f"Claim amount ₹{claim_amount:,.0f} exceeds ₹50 lakh — State Commission jurisdiction (S.35 CPA 2019).",
            "court_fee": fee,
        }
    else:
        return {
            "court": "National Consumer Disputes Redressal Commission (NCDRC)",
            "level": "national",
            "reason": f"Claim amount ₹{claim_amount:,.0f} exceeds ₹2 crore — National Commission jurisdiction (S.36 CPA 2019).",
            "court_fee": fee,
        }


# ---------------------------------------------------------------------------
# Helper: Urgency (used in the response envelope)
# ---------------------------------------------------------------------------
def _resolve_urgency(incident_date_str: str) -> dict[str, Any]:
    today = datetime.now().date()
    parsed_date = _parse_incident_date(incident_date_str)

    if parsed_date is None:
        return {
            "level": "low",
            "days_since_incident": 0,
            "days_remaining": LIMITATION_DAYS,
            "limitation_deadline": (today + timedelta(days=LIMITATION_DAYS)).isoformat(),
            "warning": f"Could not parse incident date '{incident_date_str}'. Please verify manually.",
        }

    days_since = (today - parsed_date).days
    days_remaining = max(LIMITATION_DAYS - days_since, 0)
    deadline = (parsed_date + timedelta(days=LIMITATION_DAYS)).isoformat()

    if days_since > HIGH_URGENCY_THRESHOLD:
        level, warning = "high", (
            f"⚠️ URGENT: {days_remaining} days left to file. "
            "Limitation period under S.69 CPA 2019 is nearly expired. File immediately."
        )
    elif days_since > MEDIUM_URGENCY_THRESHOLD:
        level, warning = "medium", (
            f"You have {days_remaining} days remaining. Begin the filing process soon."
        )
    else:
        level, warning = "low", None

    return {
        "level": level,
        "days_since_incident": days_since,
        "days_remaining": days_remaining,
        "limitation_deadline": deadline,
        "warning": warning,
    }


# ---------------------------------------------------------------------------
# Helper: Date parser (shared between urgency and assessment)
# ---------------------------------------------------------------------------
def _parse_incident_date(date_str: str):
    """Try multiple date formats. Returns a date object or None on failure."""
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%B %Y", "%b %Y", "%d %B %Y", "%d %b %Y"):
        try:
            return datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------------------
# Helper: Case Assessment (new in v2)
# ---------------------------------------------------------------------------
def _build_assessment(incident_date_str: str, claim_amount: float) -> dict[str, str]:
    """
    Compute the case's legal viability and recommended action.
    Pure deterministic logic — no LLM involved.
    """
    today = datetime.now().date()
    parsed_date = _parse_incident_date(incident_date_str)
    days_since = (today - parsed_date).days if parsed_date else 0

    # Limitation status
    if days_since > LIMITATION_DAYS:
        limitation_status = "expired"
        recommended_action = "consult_lawyer"
    elif days_since > NEAR_LIMIT_THRESHOLD:
        limitation_status = "near_limit"
        recommended_action = "urgent_action"
    else:
        limitation_status = "within_time"
        recommended_action = "proceed"

    # Maintainability: basic sanity check on the case data
    maintainability = "valid" if claim_amount > 0 else "invalid"

    return {
        "maintainability": maintainability,
        "limitation_status": limitation_status,
        "recommended_action": recommended_action,
    }


# ---------------------------------------------------------------------------
# Helper: Contextual notes (new in v2)
# ---------------------------------------------------------------------------
def _build_notes(jurisdiction: dict, urgency: dict, assessment: dict, location: str | None) -> list[str]:
    """
    Generate case-specific notes for the user based on computed values.
    Each note is a plain-English sentence derived from the case data.
    """
    notes = []

    # Jurisdiction note
    level_labels = {"district": "District", "state": "State", "national": "National"}
    notes.append(
        f"Your claim of ₹{urgency.get('days_remaining', 0)} days and claim amount "
        f"falls under {level_labels.get(jurisdiction['level'], 'District')} Commission jurisdiction."
    )

    # Simpler, more direct rewrite:
    notes.clear()
    notes.append(f"Your claim falls under {jurisdiction['court']} jurisdiction.")
    notes.append(f"The applicable court fee for your claim amount is {jurisdiction['court_fee']}.")

    # Urgency / limitation note
    days_remaining = urgency.get("days_remaining", LIMITATION_DAYS)
    if assessment["limitation_status"] == "expired":
        notes.append("⚠️ The 2-year limitation period has expired. You must consult a lawyer before filing.")
    elif assessment["limitation_status"] == "near_limit":
        notes.append(f"⚠️ You have only {days_remaining} days remaining to file. Take action immediately.")
    else:
        notes.append(f"You are well within the limitation period — {days_remaining} days remaining to file.")

    # Location note
    if location:
        notes.append(f"Your case will be filed in the commission serving {location}.")

    # Action note
    if assessment["recommended_action"] == "proceed":
        notes.append("Your case appears maintainable. You may proceed with filing.")
    elif assessment["recommended_action"] == "urgent_action":
        notes.append("Begin the filing process immediately to avoid the limitation deadline.")
    else:
        notes.append("Consult a qualified lawyer before proceeding — your case has a limitation risk.")

    return notes


# ---------------------------------------------------------------------------
# Helper: Personalized enriched steps (v2 upgrade)
# ---------------------------------------------------------------------------
def _build_steps(court: str, court_fee: str, claim_amount: float, location: str | None) -> list[dict[str, Any]]:
    """
    Build ordered procedure steps personalized with court name, location, and amount.
    Each step includes why, tip, and action_required for maximum user clarity.
    """
    loc_phrase = f"in {location}" if location else "at the nearest commission office"

    return [
        {
            "step_number": 1,
            "title": "Review Your Complaint Document",
            "description": (
                f"Carefully review the AI-generated complaint document for your ₹{claim_amount:,.0f} claim. "
                "Verify all facts: company name, dates, and amounts are correct before submission."
            ),
            "why": "An inaccurate complaint can be dismissed by the commission at the first hearing.",
            "tip": "Cross-check every figure against your original invoice and any receipts.",
            "action_required": True,
            "can_generate_document": True,
            "external_link": None,
        },
        {
            "step_number": 2,
            "title": "Gather Supporting Documents",
            "description": (
                "Collect all evidence: original invoice/bill, payment proof, warranty card, "
                "photos/videos of the defect, and all written communication (emails, WhatsApp screenshots) with the company."
            ),
            "why": "The commission relies entirely on documentary evidence — oral claims are not sufficient.",
            "tip": "Organise documents in a folder labeled Annexure A, B, C to match your complaint.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 3,
            "title": "Send a Formal Legal Notice to the Company",
            "description": (
                f"Send the AI-generated legal notice to the company via Speed Post with acknowledgment (AD). "
                f"Demand resolution within 15 days. Keep the postal receipt as evidence."
            ),
            "why": "A legal notice proves you attempted resolution before litigation, strengthening your case.",
            "tip": "Send it to the registered office address of the company, not a local store address.",
            "action_required": True,
            "can_generate_document": True,
            "external_link": None,
        },
        {
            "step_number": 4,
            "title": "Register on the eDaakhil Portal",
            "description": (
                "Create a complainant account on the official e-filing portal at edaakhil.nic.in. "
                "Click 'Complainant Registration', verify via Aadhaar/PAN, and confirm via OTP."
            ),
            "why": "eDaakhil is the government's mandatory portal for online consumer complaint filing.",
            "tip": "Use a personal email — not a workplace email — for all official communications.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": "https://edaakhil.nic.in",
        },
        {
            "step_number": 5,
            "title": f"File Your Complaint at the {court}",
            "description": (
                f"Log in to eDaakhil → 'File New Case' → Select '{court}'. "
                f"Upload the complaint document and all annexures. "
                f"Pay the court fee of {court_fee} online. Download the filing acknowledgment."
            ),
            "why": "This is the official act of filing that assigns your case a registered number.",
            "tip": f"If eDaakhil is unavailable, you can file physically {loc_phrase} with 3 copies of all documents.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": "https://edaakhil.nic.in",
        },
        {
            "step_number": 6,
            "title": "Await Case Number and Hearing Date",
            "description": (
                "After filing, you will receive a case number via SMS/email within 2–5 working days. "
                f"Track your case on eDaakhil. The {court} will notify you of the first hearing date."
            ),
            "why": "The case number is your proof of registration and is required for all future correspondence.",
            "tip": "Screenshot the acknowledgment page immediately — do not rely on the email alone.",
            "action_required": False,
            "can_generate_document": False,
            "external_link": "https://edaakhil.nic.in",
        },
        {
            "step_number": 7,
            "title": "Attend the Hearing",
            "description": (
                f"Appear {loc_phrase} on the hearing date. "
                "Bring 3 printed copies of all documents. Dress formally. "
                "Address the commission as 'Sir' or 'Ma'am'. If the opposite party does not appear, request an ex-parte order."
            ),
            "why": "Your physical presence demonstrates seriousness and allows you to present your case directly.",
            "tip": "Prepare a 2-minute verbal summary of your complaint — clear and factual, no emotional language.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
    ]


# ---------------------------------------------------------------------------
# Helper: Required documents list
# ---------------------------------------------------------------------------
def _build_required_documents() -> list[str]:
    return [
        "Government-issued photo identity proof (Aadhaar / PAN / Passport)",
        "Original invoice, receipt, or bill of purchase",
        "Bank statement or payment confirmation showing transaction",
        "Written communication with the company (emails, chat screenshots, letters)",
        "Photographs or videos evidencing the defect or service failure",
        "Copy of warranty card or service agreement (if applicable)",
        "Copy of the legal notice sent to the company and its postal receipt",
        "Affidavit verifying the facts stated in the complaint (some commissions require this)",
    ]


# ---------------------------------------------------------------------------
# Public entry point — routes through the workflow registry
# ---------------------------------------------------------------------------
def build_procedure_plan(case: Any) -> dict[str, Any]:
    """
    Accept a Case ORM object and return a fully structured, personalized
    procedure plan by routing through the workflow registry.

    Consumer cases use the legacy deterministic logic below.
    All other case types are handled by their dedicated workflow module.

    Deterministic. No I/O. No LLM. Fully unit-testable.
    """
    from app.workflows.registry import get_workflow_plan

    location: str | None = getattr(case, "location", None) or None
    urgency = _resolve_urgency(case.incident_date)
    assessment = _build_assessment(case.incident_date, case.claim_amount)

    # Delegate to the workflow registry (returns domain-specific plan)
    workflow_plan = get_workflow_plan(case)

    # Merge the shared urgency + assessment envelope (always computed)
    notes = _build_notes(workflow_plan["jurisdiction"], urgency, assessment, location)

    return {
        "case_id":       case.id,
        "case_title":    case.title,
        "case_status":   case.status.value if hasattr(case.status, "value") else str(case.status),
        "claim_amount":  case.claim_amount,
        "workflow":      workflow_plan.get("workflow", "consumer_complaint"),
        "applicable_laws": workflow_plan.get("applicable_laws", []),
        "available_templates": workflow_plan.get("available_templates", ["complaint"]),
        "filing_portal": workflow_plan.get("filing_portal"),
        "jurisdiction":  workflow_plan["jurisdiction"],
        "urgency":       urgency,
        "case_assessment": assessment,
        "timeline":      workflow_plan.get("timeline", {"filing": "1–3 days", "resolution": "30–90 days"}),
        "steps":         workflow_plan["steps"],
        "required_documents": workflow_plan["required_documents"],
        "notes":         notes,
        "generated_at":  datetime.utcnow().isoformat() + "Z",
    }
