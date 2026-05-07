"""
NyaayPath — Medical Negligence Workflow

Forum: Consumer Commission / Medical Council / Civil Court.
"""

from typing import Any, Optional

APPLICABLE_LAWS = [
    "Consumer Protection Act, 2019 (medical services = 'service' under S.2(42))",
    "Indian Medical Council Act, 1956",
    "Indian Penal Code S.304A (causing death by negligence)",
    "Clinical Establishments Act, 2010",
]
TEMPLATES = ["general_legal_notice"]
DOCUMENT_TYPES = {"general_legal_notice": "Medical Negligence Legal Notice"}


def resolve_jurisdiction(amount: float) -> dict:
    return {
        "court": "Consumer Commission / Medical Council / Civil Court",
        "level": "consumer_or_civil",
        "reason": "Medical negligence is actionable under CPA 2019 (quick remedy) or Civil Court (higher damages).",
        "court_fee": "₹200–₹5,000 (Consumer Commission)",
        "filing_portal": "https://edaakhil.nic.in",
    }


def build_steps(location: Optional[str]) -> list[dict]:
    return [
        {
            "step_number": 1,
            "title": "Obtain Medical Records Immediately",
            "description": "Request all medical records: admission file, discharge summary, OT notes, prescriptions. Hospitals must provide within 72 hours under MCI guidelines.",
            "why": "Records can be altered — obtaining them immediately is critical.",
            "tip": "Submit written application to the Medical Superintendent with proof of identity.",
            "action_required": True, "can_generate_document": False, "external_link": None,
        },
        {
            "step_number": 2,
            "title": "Get Independent Medical Opinion",
            "description": "Consult another specialist to assess whether the treatment was below standard of care. This opinion supports your complaint.",
            "why": "Medical negligence requires expert opinion to establish breach of duty.",
            "tip": "Retain the independent doctor's written report — it is critical evidence.",
            "action_required": True, "can_generate_document": False, "external_link": None,
        },
        {
            "step_number": 3,
            "title": "Send Legal Notice to Hospital/Doctor",
            "description": "Send formal legal notice to the hospital's Medical Director and the treating doctor demanding explanation and compensation.",
            "why": "Hospitals often settle after a credible legal notice to avoid litigation costs.",
            "tip": "Send to hospital's registered address and the doctor's NMC-registered address.",
            "action_required": True, "can_generate_document": True,
            "document_type": "general_legal_notice", "external_link": None,
        },
        {
            "step_number": 4,
            "title": "File Complaint with State Medical Council",
            "description": "File a complaint with the State Medical Council for professional misconduct. They can cancel or suspend the doctor's licence.",
            "why": "Medical Council complaints run concurrently with civil/consumer cases.",
            "tip": "NMC (National Medical Commission) is the apex body — approach them if state council is unresponsive.",
            "action_required": True, "can_generate_document": False,
            "external_link": "https://www.nmc.org.in",
        },
        {
            "step_number": 5,
            "title": "File Consumer Commission Complaint",
            "description": "File before the Consumer Commission for compensation. Medical services are 'services' under CPA 2019.",
            "why": "Consumer Commission is faster and cheaper than civil courts for medical negligence.",
            "tip": "Attach independent medical opinion and all hospital records as annexures.",
            "action_required": True, "can_generate_document": False,
            "external_link": "https://edaakhil.nic.in",
        },
    ]


def build_required_documents() -> list[str]:
    return [
        "Hospital admission and discharge summary",
        "Operation theatre notes and anaesthesia records",
        "All prescription slips and medical reports",
        "Hospital bills and payment receipts",
        "Independent medical expert opinion",
        "Photographs (if visible injury/deformity)",
        "Death certificate and post-mortem report (if fatality)",
        "Copy of legal notice and postal acknowledgment",
        "Government-issued photo identity proof",
    ]


def build_plan(case: Any) -> dict:
    location = getattr(case, "location", None) or None
    amount = float(getattr(case, "claim_amount", 0) or 0)
    return {
        "workflow": "medical_negligence",
        "applicable_laws": APPLICABLE_LAWS,
        "available_templates": TEMPLATES,
        "filing_portal": "https://edaakhil.nic.in",
        "jurisdiction": resolve_jurisdiction(amount),
        "steps": build_steps(location),
        "required_documents": build_required_documents(),
        "timeline": {"filing": "2–4 weeks", "resolution": "6 months – 2 years"},
    }
