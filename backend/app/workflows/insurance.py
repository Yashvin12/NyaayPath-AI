"""
NyaayPath — Insurance Dispute Workflow

Forum: IRDAI Insurance Ombudsman / Consumer Commission.
"""

from typing import Any, Optional

APPLICABLE_LAWS = [
    "Insurance Act, 1938",
    "IRDAI (Protection of Policyholders' Interests) Regulations, 2017",
    "Consumer Protection Act, 2019",
]
TEMPLATES = ["general_legal_notice"]
DOCUMENT_TYPES = {"general_legal_notice": "Insurance Dispute Legal Notice"}


def resolve_jurisdiction(amount: float) -> dict:
    return {
        "court": "IRDAI Insurance Ombudsman / Consumer Commission",
        "level": "ombudsman",
        "reason": "Insurance Ombudsman handles disputes up to ₹30 lakh. Consumer Commission for higher amounts.",
        "court_fee": "Free (Ombudsman) / ₹200+ (Consumer Commission)",
        "filing_portal": "https://ecoi.co.in",
    }


def build_steps(location: Optional[str]) -> list[dict]:
    return [
        {
            "step_number": 1,
            "title": "Request Written Rejection Letter",
            "description": "Ask the insurer for a written rejection with reasons. Mandatory for Ombudsman filing.",
            "why": "The Ombudsman requires insurer's written decision before intervening.",
            "tip": "Send the request in writing via email to create a paper trail.",
            "action_required": True, "can_generate_document": False, "external_link": None,
        },
        {
            "step_number": 2,
            "title": "Send Legal Notice to Insurer",
            "description": "Send formal legal notice to the insurer's Grievance Officer demanding settlement within 15 days.",
            "why": "Notice triggers internal review and documents pre-litigation effort.",
            "tip": "Address it to the Grievance Officer at the registered head office.",
            "action_required": True, "can_generate_document": True,
            "document_type": "general_legal_notice", "external_link": None,
        },
        {
            "step_number": 3,
            "title": "File IRDAI Ombudsman Complaint",
            "description": "File on ecoi.co.in. Covers claims up to ₹30 lakh. Free and resolves in 90 days.",
            "why": "Binding on insurer, free, and faster than courts.",
            "tip": "Must have filed with insurer first and waited 30 days.",
            "action_required": True, "can_generate_document": False,
            "external_link": "https://ecoi.co.in",
        },
        {
            "step_number": 4,
            "title": "File Consumer Commission Complaint",
            "description": "For claims over ₹30 lakh or unsatisfactory Ombudsman outcome, file before Consumer Commission.",
            "why": "Consumer Commissions award higher compensation and punitive damages.",
            "tip": "Attach Ombudsman order to strengthen your case.",
            "action_required": False, "can_generate_document": False,
            "external_link": "https://edaakhil.nic.in",
        },
    ]


def build_required_documents() -> list[str]:
    return [
        "Insurance policy document",
        "Claim application submitted to insurer",
        "Claim rejection letter (with reasons)",
        "Hospital bills / medical records / loss assessment report",
        "All correspondence with insurer (emails, letters)",
        "Premium payment receipts",
        "Government-issued photo identity proof",
    ]


def build_plan(case: Any) -> dict:
    location = getattr(case, "location", None) or None
    amount = float(getattr(case, "claim_amount", 0) or 0)
    return {
        "workflow": "insurance_dispute",
        "applicable_laws": APPLICABLE_LAWS,
        "available_templates": TEMPLATES,
        "filing_portal": "https://ecoi.co.in",
        "jurisdiction": resolve_jurisdiction(amount),
        "steps": build_steps(location),
        "required_documents": build_required_documents(),
        "timeline": {"filing": "1–2 weeks", "resolution": "30–90 days"},
    }
