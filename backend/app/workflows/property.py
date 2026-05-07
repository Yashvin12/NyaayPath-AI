"""
NyaayPath — Property Dispute Workflow

GPS steps for property-related legal matters:
  - Builder delays, RERA violations, title disputes, partition suits,
    illegal possession, sale deed fraud, construction defects.

Forum: RERA Authority / Civil Court / Revenue Court.
"""

from typing import Any, Optional

APPLICABLE_LAWS = [
    "Real Estate (Regulation and Development) Act, 2016 (RERA)",
    "Transfer of Property Act, 1882",
    "Registration Act, 1908",
    "Specific Relief Act, 1963",
    "Code of Civil Procedure, 1908",
]
TEMPLATES = ["property_legal_notice"]
DOCUMENT_TYPES = {
    "property_legal_notice": "Property Legal Notice",
}


def resolve_jurisdiction(location: Optional[str], amount: float) -> dict:
    return {
        "court": "Civil Court / RERA Authority",
        "level": "civil",
        "reason": "Property disputes are adjudicated by Civil Courts or RERA Authority depending on the nature of the dispute.",
        "court_fee": "As per State Court Fee Act (typically 1–3% of property value for civil suits)",
        "filing_portal": "https://rera.gov.in",
    }


def build_steps(location: Optional[str], amount: float) -> list[dict]:
    loc = f"in {location}" if location else "in your jurisdiction"
    return [
        {
            "step_number": 1,
            "title": "Consult a Property / Civil Lawyer",
            "description": (
                "Engage a qualified civil or property lawyer to review your case. "
                "Property disputes involve complex title verification, registration laws, and court procedures."
            ),
            "why": "Property matters require professional legal assessment — DIY filing risks losing your title.",
            "tip": "Check the Bar Council of India's website or local bar association for empanelled lawyers.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 2,
            "title": "Verify Title & Documents",
            "description": (
                "Collect and verify: Sale Deed, Mother Deed (chain of title), Encumbrance Certificate, "
                "Khata/Patta, Tax receipts, and any builder-buyer agreement."
            ),
            "why": "Title defects are the most common ground for dismissal in property suits.",
            "tip": "Get an Encumbrance Certificate from the Sub-Registrar's office to check for loans or liabilities.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 3,
            "title": "Send a Formal Legal Notice",
            "description": (
                "Send the AI-generated Property Legal Notice to the opposite party via Speed Post (AD). "
                "State your grievance clearly and demand action within 30 days."
            ),
            "why": "A legal notice is a prerequisite for most civil suits and shows bona fide intent.",
            "tip": "Send notice to the party's last known address and their registered office if a company.",
            "action_required": True,
            "can_generate_document": True,
            "document_type": "property_legal_notice",
            "external_link": None,
        },
        {
            "step_number": 4,
            "title": "File RERA Complaint (if Builder Delay / RERA violation)",
            "description": (
                "If the dispute involves a registered builder or developer, file a complaint on the "
                "state RERA portal. Provide the RERA registration number, project details, and booking documents."
            ),
            "why": "RERA provides faster relief (60 days) compared to civil courts for builder disputes.",
            "tip": "Check if your builder is RERA-registered at rera.gov.in before filing.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": "https://rera.gov.in",
        },
        {
            "step_number": 5,
            "title": "File Civil Suit in Civil Court",
            "description": (
                f"File a civil suit {loc} for possession, injunction, specific performance, or partition "
                "as applicable. Your lawyer will draft the plaint and file with the court fee."
            ),
            "why": "Civil suits provide comprehensive remedies including title declaration, possession, and damages.",
            "tip": "Consider seeking a temporary injunction to preserve the status quo during litigation.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 6,
            "title": "Attend Court Hearings",
            "description": (
                "Attend all hearings as directed by the court. Bring original documents and certified copies. "
                "Your lawyer will argue the case; be present to provide instructions."
            ),
            "why": "Civil property suits typically take 1–3 years — consistent presence is essential.",
            "tip": "Keep a case diary with every hearing date, order, and next steps.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
    ]


def build_required_documents() -> list[str]:
    return [
        "Sale Deed / Conveyance Deed (original + certified copy)",
        "Mother Deed / Chain of Title documents",
        "Encumbrance Certificate (from Sub-Registrar's office)",
        "Property Tax receipts (last 3 years)",
        "Khata / Patta / Revenue record extract",
        "Builder-Buyer Agreement and payment receipts (if applicable)",
        "RERA registration certificate of the project (if applicable)",
        "Photographs of the property / construction",
        "Copy of legal notice sent and postal acknowledgment",
        "Government-issued photo identity proof",
    ]


def build_plan(case: Any) -> dict:
    location = getattr(case, "location", None) or None
    amount = float(getattr(case, "claim_amount", 0) or 0)
    jurisdiction = resolve_jurisdiction(location, amount)
    steps = build_steps(location, amount)
    return {
        "workflow": "property_dispute",
        "applicable_laws": APPLICABLE_LAWS,
        "available_templates": TEMPLATES,
        "filing_portal": jurisdiction.get("filing_portal"),
        "jurisdiction": jurisdiction,
        "steps": steps,
        "required_documents": build_required_documents(),
        "timeline": {"filing": "1–4 weeks (with lawyer)", "resolution": "6 months – 3 years"},
    }
