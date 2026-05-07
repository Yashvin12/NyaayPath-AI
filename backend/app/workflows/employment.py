"""
NyaayPath — Employment / Labour Dispute Workflow

GPS steps for employment matters:
  - Salary non-payment, wrongful termination, PF/ESI default,
    workplace harassment, bonus disputes, retrenchment.

Forum: Labour Commissioner / Labour Court / Industrial Tribunal.
"""

from typing import Any, Optional

APPLICABLE_LAWS = [
    "Industrial Disputes Act, 1947",
    "Payment of Wages Act, 1936",
    "Employees' Provident Funds and Miscellaneous Provisions Act, 1952",
    "Shops and Commercial Establishments Act (State-specific)",
    "Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013",
    "Payment of Gratuity Act, 1972",
]
TEMPLATES = ["salary_recovery_notice", "wrongful_termination_notice"]
DOCUMENT_TYPES = {
    "salary_recovery_notice":       "Salary Recovery Legal Notice",
    "wrongful_termination_notice":  "Wrongful Termination Legal Notice",
}


def resolve_jurisdiction(location: Optional[str]) -> dict:
    return {
        "court": "Labour Commissioner / Labour Court / Industrial Tribunal",
        "level": "labour",
        "reason": "Employment disputes are adjudicated by Labour Courts or Industrial Tribunals under the Industrial Disputes Act, 1947.",
        "court_fee": "Nominal / nil (Labour Courts are low-cost forums)",
        "filing_portal": "https://labour.gov.in",
    }


def build_steps(location: Optional[str]) -> list[dict]:
    loc = f"in {location}" if location else "at the Labour Commissioner's office"
    return [
        {
            "step_number": 1,
            "title": "Gather Your Employment Documents",
            "description": (
                "Collect: offer letter, appointment letter, salary slips, Form 16, PF passbook, "
                "termination letter (if any), and all correspondence with HR."
            ),
            "why": "Labour tribunals are document-driven — your employment relationship must be proven.",
            "tip": "Download your PF statement from the EPFO portal (epfindia.gov.in) immediately.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": "https://epfindia.gov.in",
        },
        {
            "step_number": 2,
            "title": "Send a Legal Notice to the Employer",
            "description": (
                "Send the AI-generated legal notice to the employer via Speed Post (AD). "
                "Demand unpaid salary / reinstatement / severance within 15 days."
            ),
            "why": "A formal notice often triggers quick settlement and is evidence of pre-litigation effort.",
            "tip": "Address it to the HR Head and the Managing Director at the company's registered address.",
            "action_required": True,
            "can_generate_document": True,
            "document_type": "salary_recovery_notice",
            "external_link": None,
        },
        {
            "step_number": 3,
            "title": "File Complaint with Labour Commissioner",
            "description": (
                f"File a complaint {loc} under the applicable labour law. "
                "For salary dues: Payment of Wages Act. For termination: Industrial Disputes Act. "
                "For PF default: EPFO office."
            ),
            "why": "The Labour Commissioner can mediate and direct the employer to pay within weeks.",
            "tip": "The limitation period for salary disputes is 1–3 years depending on the Act.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": "https://labour.gov.in",
        },
        {
            "step_number": 4,
            "title": "File PF/ESI Complaint with EPFO",
            "description": (
                "If PF contributions were deducted but not deposited, file a complaint with the "
                "regional EPFO office. EPFO can attach employer assets and recover dues."
            ),
            "why": "Non-deposit of PF is a criminal offence under EPF Act — EPFO acts quickly.",
            "tip": "Check your PF passbook online at epfindia.gov.in to verify deposit status.",
            "action_required": False,
            "can_generate_document": False,
            "external_link": "https://epfindia.gov.in",
        },
        {
            "step_number": 5,
            "title": "Approach Labour Court / Industrial Tribunal",
            "description": (
                "If the Labour Commissioner's conciliation fails, file a reference before the Labour Court "
                "(for individual disputes) or Industrial Tribunal (for collective disputes)."
            ),
            "why": "Labour Courts can award reinstatement with back wages — a powerful remedy.",
            "tip": "File within the limitation period: 3 years for salary (Payment of Wages Act).",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
    ]


def build_required_documents() -> list[str]:
    return [
        "Employment offer letter and appointment letter",
        "Salary slips for the relevant months",
        "Bank statements showing salary credits (or absence thereof)",
        "PF passbook / Form 16 / EPF account statement",
        "Termination letter or notice of retrenchment (if applicable)",
        "All written communications with employer / HR (emails, letters)",
        "Copy of employment contract / service agreement",
        "Copy of legal notice sent and postal acknowledgment (AD card)",
        "Government-issued photo identity proof",
    ]


def build_plan(case: Any) -> dict:
    location = getattr(case, "location", None) or None
    jurisdiction = resolve_jurisdiction(location)
    steps = build_steps(location)
    return {
        "workflow": "employment_labour",
        "applicable_laws": APPLICABLE_LAWS,
        "available_templates": TEMPLATES,
        "filing_portal": "https://labour.gov.in",
        "jurisdiction": jurisdiction,
        "steps": steps,
        "required_documents": build_required_documents(),
        "timeline": {"filing": "1–2 weeks", "resolution": "3–18 months"},
    }
