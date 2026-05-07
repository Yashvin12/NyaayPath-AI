"""
NyaayPath — Consumer Dispute Workflow

GPS steps for Consumer Protection Act, 2019 cases:
  - Defective products, deficient services, e-commerce fraud,
    banking/telecom/insurance consumer issues, unfair trade practices.

Forum: District / State / National Consumer Commission (eDaakhil).
"""

from datetime import datetime, timedelta
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Constants (CPA 2019)
# ---------------------------------------------------------------------------
LIMITATION_DAYS    = 730   # S.69 CPA 2019 — 2-year window
DISTRICT_LIMIT     = 5_000_000   # ≤ ₹50L  → District (S.34)
STATE_LIMIT        = 20_000_000  # ≤ ₹2Cr  → State   (S.47)

_COURT_FEE_TABLE = [
    (500_000,    "₹200"),
    (1_000_000,  "₹400"),
    (2_000_000,  "₹1,000"),
    (5_000_000,  "₹2,000"),
    (10_000_000, "₹4,000"),
    (20_000_000, "₹5,000"),
]
_NCDRC_FEE = "₹5,000 + ₹2,500 per additional crore (max ₹50,000)"

APPLICABLE_LAWS = [
    "Consumer Protection Act, 2019",
    "Consumer Protection Rules, 2020",
]
TEMPLATES = ["complaint", "legal_notice"]
DOCUMENT_TYPES = {
    "complaint":     "Consumer Complaint",
    "legal_notice":  "Legal Notice (Consumer)",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _court_fee(amount: float) -> str:
    for limit, fee in _COURT_FEE_TABLE:
        if amount <= limit:
            return fee
    return _NCDRC_FEE


def resolve_jurisdiction(claim_amount: float) -> dict:
    fee = _court_fee(claim_amount)
    if claim_amount <= DISTRICT_LIMIT:
        return {
            "court":      "District Consumer Disputes Redressal Commission",
            "level":      "district",
            "reason":     f"Claim ₹{claim_amount:,.0f} ≤ ₹50 lakh → District Commission (S.34 CPA 2019).",
            "court_fee":  fee,
            "filing_portal": "https://edaakhil.nic.in",
        }
    elif claim_amount <= STATE_LIMIT:
        return {
            "court":      "State Consumer Disputes Redressal Commission",
            "level":      "state",
            "reason":     f"Claim ₹{claim_amount:,.0f} > ₹50 lakh → State Commission (S.47 CPA 2019).",
            "court_fee":  fee,
            "filing_portal": "https://edaakhil.nic.in",
        }
    else:
        return {
            "court":      "National Consumer Disputes Redressal Commission (NCDRC)",
            "level":      "national",
            "reason":     f"Claim ₹{claim_amount:,.0f} > ₹2 crore → NCDRC (S.58 CPA 2019).",
            "court_fee":  fee,
            "filing_portal": "https://edaakhil.nic.in",
        }


# ---------------------------------------------------------------------------
# GPS Steps
# ---------------------------------------------------------------------------
def build_steps(court: str, court_fee: str, claim_amount: float, location: Optional[str]) -> list[dict]:
    loc = f"in {location}" if location else "at the nearest commission office"
    return [
        {
            "step_number": 1,
            "title": "Review Your AI-Generated Complaint",
            "description": (
                f"Review the AI-generated complaint for your ₹{claim_amount:,.0f} claim. "
                "Verify all facts: company name, dates, and amounts."
            ),
            "why": "An inaccurate complaint can be dismissed at the first hearing.",
            "tip": "Cross-check every figure against your original invoice.",
            "action_required": True,
            "can_generate_document": True,
            "document_type": "complaint",
            "external_link": None,
        },
        {
            "step_number": 2,
            "title": "Gather Supporting Documents",
            "description": (
                "Collect: original invoice, payment proof, warranty card, photos/videos of defect, "
                "and all written communications (emails, WhatsApp screenshots)."
            ),
            "why": "The commission relies entirely on documentary evidence.",
            "tip": "Label documents as Annexure A, B, C to match your complaint.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 3,
            "title": "Send a Formal Legal Notice",
            "description": (
                "Send the AI-generated legal notice to the company via Speed Post (AD). "
                "Demand resolution within 15 days. Keep the postal receipt."
            ),
            "why": "A legal notice proves you attempted resolution before litigation.",
            "tip": "Send it to the company's registered office, not a local store address.",
            "action_required": True,
            "can_generate_document": True,
            "document_type": "legal_notice",
            "external_link": None,
        },
        {
            "step_number": 4,
            "title": "Register on eDaakhil Portal",
            "description": (
                "Create a complainant account at edaakhil.nic.in. "
                "Click 'Complainant Registration', verify via Aadhaar/PAN, confirm via OTP."
            ),
            "why": "eDaakhil is the mandatory government portal for online consumer complaint filing.",
            "tip": "Use a personal email — not a workplace email — for official communications.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": "https://edaakhil.nic.in",
        },
        {
            "step_number": 5,
            "title": f"File at the {court}",
            "description": (
                f"Log in to eDaakhil → 'File New Case' → Select '{court}'. "
                f"Upload the complaint + annexures. Pay court fee of {court_fee}. "
                "Download the filing acknowledgment."
            ),
            "why": "This official act assigns your case a registered number.",
            "tip": f"If eDaakhil is unavailable, file physically {loc} with 3 copies.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": "https://edaakhil.nic.in",
        },
        {
            "step_number": 6,
            "title": "Await Case Number & Hearing Date",
            "description": (
                "You will receive a case number via SMS/email within 2–5 working days. "
                f"Track your case on eDaakhil. The {court} will notify you of the first hearing."
            ),
            "why": "The case number is required for all future correspondence.",
            "tip": "Screenshot the acknowledgment page — do not rely on the email alone.",
            "action_required": False,
            "can_generate_document": False,
            "external_link": "https://edaakhil.nic.in",
        },
        {
            "step_number": 7,
            "title": "Attend the Hearing",
            "description": (
                f"Appear {loc} on the hearing date. Bring 3 printed copies of all documents. "
                "Address the commission as 'Sir' or 'Ma'am'. "
                "If the opposite party does not appear, request an ex-parte order."
            ),
            "why": "Your presence demonstrates seriousness and lets you present your case directly.",
            "tip": "Prepare a 2-minute verbal summary — clear, factual, no emotional language.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
    ]


def build_required_documents() -> list[str]:
    return [
        "Government-issued photo identity proof (Aadhaar / PAN / Passport)",
        "Original invoice, receipt, or bill of purchase",
        "Bank statement or payment confirmation showing transaction",
        "Written communications with the company (emails, screenshots, letters)",
        "Photographs or videos evidencing the defect or service failure",
        "Copy of warranty card or service agreement (if applicable)",
        "Copy of legal notice sent to the company and postal receipt (AD card)",
        "Affidavit verifying facts stated in the complaint (if required by commission)",
    ]


def build_plan(case: Any) -> dict:
    """Main entry point — called by the workflow registry."""
    location = getattr(case, "location", None) or None
    amount = float(getattr(case, "claim_amount", 0) or 0)

    jurisdiction = resolve_jurisdiction(amount)
    steps = build_steps(
        court=jurisdiction["court"],
        court_fee=jurisdiction["court_fee"],
        claim_amount=amount,
        location=location,
    )

    return {
        "workflow": "consumer_complaint",
        "applicable_laws": APPLICABLE_LAWS,
        "available_templates": TEMPLATES,
        "filing_portal": jurisdiction.get("filing_portal"),
        "jurisdiction": jurisdiction,
        "steps": steps,
        "required_documents": build_required_documents(),
        "timeline": {"filing": "1–3 days", "resolution": "30–90 days"},
    }
