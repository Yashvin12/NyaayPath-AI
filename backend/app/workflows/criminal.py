"""
NyaayPath — Criminal / Scam / Fraud / Cybercrime Workflow

GPS steps for criminal matters including:
  - Online fraud, phishing, investment scams, UPI fraud
  - Physical cheating/fraud (IPC S.420)
  - Cybercrime (IT Act, 2000)
  - Data theft, hacking, morphed images

Forum: Police Station / Cyber Crime Cell / Magistrate Court.
"""

from typing import Any, Optional

APPLICABLE_LAWS_FRAUD = [
    "Indian Penal Code, 1860 — S.420 (Cheating), S.406 (Criminal Breach of Trust)",
    "Indian Penal Code, 1860 — S.415 (Cheating), S.468 (Forgery for cheating)",
    "Code of Criminal Procedure, 1973",
]
APPLICABLE_LAWS_CYBER = [
    "Information Technology Act, 2000 — S.66 (Computer-related offence), S.66C (Identity theft), S.66D (Cheating by personation)",
    "Information Technology Act, 2000 — S.67 (Publishing obscene material)",
    "Indian Penal Code, 1860 — S.420, S.468, S.471",
]
TEMPLATES = ["police_complaint", "cybercrime_complaint"]
DOCUMENT_TYPES = {
    "police_complaint":     "Police Complaint / FIR",
    "cybercrime_complaint": "Cyber Crime Complaint",
}


def resolve_jurisdiction(location: Optional[str]) -> dict:
    return {
        "court": "Police Station / Cyber Crime Cell / Judicial Magistrate",
        "level": "criminal",
        "reason": "Criminal fraud and cybercrime are cognizable offences investigated by police under CrPC.",
        "court_fee": "No court fee for FIR / police complaint",
        "filing_portal": "https://cybercrime.gov.in",
    }


def build_steps_fraud(location: Optional[str]) -> list[dict]:
    loc = f"in {location}" if location else "at your nearest police station"
    return [
        {
            "step_number": 1,
            "title": "Preserve All Evidence Immediately",
            "description": (
                "Screenshot all transactions, messages, emails, and social media interactions. "
                "Do NOT delete any communications. Save originals and backups."
            ),
            "why": "Digital evidence degrades quickly — preservation is the most critical first step.",
            "tip": "Use screen recording for dynamic content. Store copies in cloud + local storage.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 2,
            "title": "Contact Your Bank Immediately (if money lost)",
            "description": (
                "Call your bank's 24x7 helpline to freeze/block any ongoing transactions. "
                "File a chargeback request if payment was made by card. RBI allows 24-hour reversal window."
            ),
            "why": "Quick bank intervention can recover funds before the fraudster withdraws them.",
            "tip": "Note the reference number of every call to the bank for future use.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 3,
            "title": "File Complaint on Cyber Crime Portal",
            "description": (
                "Visit cybercrime.gov.in → 'Report Cyber Crime'. "
                "Select 'Financial Fraud' or appropriate category. "
                "Upload all screenshots and evidence. Note the complaint number."
            ),
            "why": "Online portal complaints are routed to the Cyber Crime Cell directly and faster than police stations.",
            "tip": "The National Cyber Crime Helpline is 1930 — available 24x7.",
            "action_required": True,
            "can_generate_document": True,
            "document_type": "cybercrime_complaint",
            "external_link": "https://cybercrime.gov.in",
        },
        {
            "step_number": 4,
            "title": "File FIR at Police Station",
            "description": (
                f"Visit the police station {loc} with a written complaint. "
                "Insist on registering an FIR (not just an NC/NCR). "
                "If refused, approach the SP/DSP or file a complaint before the Magistrate."
            ),
            "why": "An FIR triggers the formal criminal investigation process.",
            "tip": "Under S.154 CrPC, the police MUST register an FIR for a cognizable offence. You can demand this right.",
            "action_required": True,
            "can_generate_document": True,
            "document_type": "police_complaint",
            "external_link": None,
        },
        {
            "step_number": 5,
            "title": "Approach Magistrate if FIR Refused",
            "description": (
                "If the police refuse to register your FIR, file a complaint under S.156(3) CrPC "
                "before the Judicial Magistrate. The Magistrate can direct the police to investigate."
            ),
            "why": "Magistrate intervention is your legal remedy when police fail to act.",
            "tip": "Hire a criminal lawyer to draft the S.156(3) petition — it requires proper legal form.",
            "action_required": False,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 6,
            "title": "Follow Up with Investigation Officer",
            "description": (
                "Note the IO's name and badge number. Follow up every 2 weeks. "
                "Request a certified copy of the FIR and case status."
            ),
            "why": "Active follow-up prevents cases from going cold.",
            "tip": "You can file a 'Progress Report' application with the SP if the investigation stalls.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
    ]


def build_required_documents() -> list[str]:
    return [
        "Screenshots of all fraudulent messages, emails, or social media posts",
        "Bank statements showing fraudulent transactions",
        "UPI/payment app transaction history (screenshot + PDF)",
        "Any agreements, contracts, or documents sent by the fraudster",
        "Phone call recordings (if available)",
        "Acknowledgment of complaint from cybercrime.gov.in portal",
        "Government-issued photo identity proof",
        "Written complaint / FIR copy",
    ]


def build_plan(case: Any) -> dict:
    location = getattr(case, "location", None) or None
    category = getattr(case, "category", "CRIMINAL_SCAM_FRAUD") or "CRIMINAL_SCAM_FRAUD"
    is_cyber = "CYBER" in str(category).upper()

    jurisdiction = resolve_jurisdiction(location)
    steps = build_steps_fraud(location)

    return {
        "workflow": "cybercrime" if is_cyber else "criminal_fraud",
        "applicable_laws": APPLICABLE_LAWS_CYBER if is_cyber else APPLICABLE_LAWS_FRAUD,
        "available_templates": TEMPLATES,
        "filing_portal": jurisdiction.get("filing_portal"),
        "jurisdiction": jurisdiction,
        "steps": steps,
        "required_documents": build_required_documents(),
        "timeline": {"filing": "Immediate (24–48 hrs)", "resolution": "3 months – 2 years"},
    }
