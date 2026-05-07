"""
NyaayPath — Tenancy / Rental Dispute Workflow

GPS steps for landlord-tenant disputes:
  - Security deposit retention, illegal eviction, rent increase disputes,
    maintenance failures, lease agreement violations.

Forum: Rent Controller / Civil Court (as per State Rent Control Act).
"""

from typing import Any, Optional

APPLICABLE_LAWS = [
    "State Rent Control Act (varies by state)",
    "Transfer of Property Act, 1882 — S.105 to S.117",
    "Code of Civil Procedure, 1908",
    "Consumer Protection Act, 2019 (if landlord is a commercial entity)",
]
TEMPLATES = ["tenant_notice", "eviction_notice"]
DOCUMENT_TYPES = {
    "tenant_notice":   "Tenant Legal Notice",
    "eviction_notice": "Eviction Notice",
}


def resolve_jurisdiction(location: Optional[str]) -> dict:
    return {
        "court": "Rent Control Court / Civil Court",
        "level": "civil",
        "reason": "Tenancy disputes are governed by State Rent Control Acts and adjudicated by Rent Controllers or Civil Courts.",
        "court_fee": "Nominal (varies by state — typically ₹100–₹1,000)",
        "filing_portal": None,
    }


def build_steps(location: Optional[str]) -> list[dict]:
    loc = f"in {location}" if location else "at the local Rent Controller's office"
    return [
        {
            "step_number": 1,
            "title": "Review Your Rental Agreement",
            "description": (
                "Carefully read the rental/lease agreement. Identify the clauses on security deposit, "
                "notice period, maintenance responsibilities, and grounds for termination."
            ),
            "why": "Your rights and obligations are defined by the agreement — you must know them before acting.",
            "tip": "If the agreement was unregistered, it still has evidentiary value but may limit certain reliefs.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 2,
            "title": "Send a Formal Legal Notice to Landlord",
            "description": (
                "Send the AI-generated Tenant Legal Notice via Speed Post (AD). "
                "Clearly state the grievance (deposit retention, illegal eviction, etc.) "
                "and demand resolution within 15–30 days."
            ),
            "why": "A notice creates a legal record and is required before filing in most courts.",
            "tip": "Keep the postal receipt and AD card — these are critical evidence in court.",
            "action_required": True,
            "can_generate_document": True,
            "document_type": "tenant_notice",
            "external_link": None,
        },
        {
            "step_number": 3,
            "title": "File Complaint with Rent Controller",
            "description": (
                f"File a complaint {loc} under the applicable State Rent Control Act. "
                "For security deposit disputes, attach the rental agreement, payment receipts, and the legal notice."
            ),
            "why": "The Rent Controller has exclusive jurisdiction over rent disputes in most states.",
            "tip": "Check the specific Rent Control Act applicable in your state — laws vary significantly.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 4,
            "title": "File Police Complaint for Illegal Eviction",
            "description": (
                "If you face illegal eviction (forcible entry, lock change, threat), "
                "file a police complaint for breach of peace and trespass (IPC S.441)."
            ),
            "why": "Illegal eviction without court order is a criminal offence.",
            "tip": "Document the eviction with photos, videos, and witness statements immediately.",
            "action_required": False,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 5,
            "title": "Approach Civil Court for Injunction",
            "description": (
                "If immediate relief is required (to prevent eviction or recover possession), "
                "file for a temporary injunction in Civil Court under Order XXXIX CPC."
            ),
            "why": "An injunction prevents irreversible harm while the main case is decided.",
            "tip": "Hire a civil lawyer for injunction petitions — they require legal precision.",
            "action_required": False,
            "can_generate_document": False,
            "external_link": None,
        },
    ]


def build_required_documents() -> list[str]:
    return [
        "Original rental/lease agreement (registered or unregistered)",
        "Security deposit payment receipt or bank transfer proof",
        "Rent receipts for the tenancy period",
        "All written communication with the landlord (emails, WhatsApp, letters)",
        "Photographs of the property condition at entry and exit",
        "Utility bills (electricity, water) showing occupancy",
        "Copy of legal notice sent and postal acknowledgment (AD card)",
        "Government-issued photo identity proof",
    ]


def build_plan(case: Any) -> dict:
    location = getattr(case, "location", None) or None
    jurisdiction = resolve_jurisdiction(location)
    steps = build_steps(location)
    return {
        "workflow": "tenancy_rental",
        "applicable_laws": APPLICABLE_LAWS,
        "available_templates": TEMPLATES,
        "filing_portal": None,
        "jurisdiction": jurisdiction,
        "steps": steps,
        "required_documents": build_required_documents(),
        "timeline": {"filing": "1–2 weeks", "resolution": "3–12 months"},
    }
