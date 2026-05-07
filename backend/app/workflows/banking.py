"""
NyaayPath — Banking & Financial Dispute Workflow

GPS steps for banking and financial matters:
  - Unauthorised debits, loan fraud, account freeze, credit card disputes,
    UPI fraud, ATM skimming, mortgage issues, NBFC defaults.

Forum: Banking Ombudsman (RBI) / Consumer Commission / DRT.
"""

from typing import Any, Optional

APPLICABLE_LAWS = [
    "Banking Regulation Act, 1949",
    "Reserve Bank of India Act, 1934",
    "RBI Integrated Ombudsman Scheme, 2021",
    "Consumer Protection Act, 2019",
    "Recovery of Debts and Bankruptcy Act, 1993 (DRT)",
    "SARFAESI Act, 2002",
]
TEMPLATES = ["general_legal_notice"]
DOCUMENT_TYPES = {
    "general_legal_notice": "Banking Legal Notice",
}


def resolve_jurisdiction(amount: float) -> dict:
    return {
        "court": "RBI Banking Ombudsman / Consumer Commission",
        "level": "ombudsman",
        "reason": "Banking disputes are primarily handled by the RBI Integrated Ombudsman Scheme — free and fast.",
        "court_fee": "Free (RBI Ombudsman) / ₹200+ (Consumer Commission)",
        "filing_portal": "https://cms.rbi.org.in",
    }


def build_steps(location: Optional[str], amount: float) -> list[dict]:
    return [
        {
            "step_number": 1,
            "title": "Report to Your Bank Immediately",
            "description": (
                "Call the bank's 24x7 helpline. Report the unauthorized transaction. "
                "Request immediate account block if necessary. Note the complaint reference number."
            ),
            "why": "RBI mandates banks to reverse unauthorized transactions if reported within 3–7 days.",
            "tip": "The RBI zero-liability rule applies if the fraud was not due to your negligence.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": None,
        },
        {
            "step_number": 2,
            "title": "File Written Complaint with Bank's Grievance Cell",
            "description": (
                "Submit a written complaint to the bank's Branch Manager and escalate to the "
                "Nodal Officer. The bank must respond within 30 days."
            ),
            "why": "RBI Ombudsman requires proof that you complained to the bank first.",
            "tip": "Keep the complaint reference number — it is mandatory for the Ombudsman complaint.",
            "action_required": True,
            "can_generate_document": True,
            "document_type": "general_legal_notice",
            "external_link": None,
        },
        {
            "step_number": 3,
            "title": "File Complaint with RBI Banking Ombudsman",
            "description": (
                "If the bank doesn't resolve within 30 days or responds unsatisfactorily, "
                "file a complaint on the RBI CMS portal (cms.rbi.org.in). "
                "It's free, online, and covers all scheduled banks."
            ),
            "why": "The Ombudsman can award up to ₹20 lakh in compensation — binding on the bank.",
            "tip": "You must have complained to the bank first and waited 30 days before approaching the Ombudsman.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": "https://cms.rbi.org.in",
        },
        {
            "step_number": 4,
            "title": "File Cyber Crime Complaint (if online fraud)",
            "description": (
                "For UPI fraud, ATM skimming, or phishing, simultaneously file on "
                "cybercrime.gov.in. Call the National Cyber Crime Helpline: 1930."
            ),
            "why": "Dual filing maximizes chances of fund recovery and criminal action.",
            "tip": "Include transaction IDs, UTR numbers, and beneficiary bank details in your complaint.",
            "action_required": True,
            "can_generate_document": False,
            "external_link": "https://cybercrime.gov.in",
        },
        {
            "step_number": 5,
            "title": "File Consumer Commission Complaint (if large amount)",
            "description": (
                f"For disputes over ₹1 lakh or if Ombudsman is unavailable, "
                "file before the Consumer Commission for deficiency in banking service."
            ),
            "why": "Consumer Commission can award compensation + interest beyond the Ombudsman's ₹20L cap.",
            "tip": "Banking services are explicitly covered under S.2(42) of the Consumer Protection Act, 2019.",
            "action_required": False,
            "can_generate_document": False,
            "external_link": "https://edaakhil.nic.in",
        },
    ]


def build_required_documents() -> list[str]:
    return [
        "Bank account statements (last 6 months)",
        "Bank passbook or transaction history showing disputed transactions",
        "Screenshots of unauthorized transactions / UPI payment history",
        "Bank's written response to your complaint (if received)",
        "ATM transaction slip or failed transaction receipt",
        "Email/SMS alerts from the bank regarding the transaction",
        "Copy of complaint filed with the bank and reference number",
        "Government-issued photo identity proof",
    ]


def build_plan(case: Any) -> dict:
    location = getattr(case, "location", None) or None
    amount = float(getattr(case, "claim_amount", 0) or 0)
    jurisdiction = resolve_jurisdiction(amount)
    steps = build_steps(location, amount)
    return {
        "workflow": "banking_financial",
        "applicable_laws": APPLICABLE_LAWS,
        "available_templates": TEMPLATES,
        "filing_portal": "https://cms.rbi.org.in",
        "jurisdiction": jurisdiction,
        "steps": steps,
        "required_documents": build_required_documents(),
        "timeline": {"filing": "1–3 days", "resolution": "30–90 days (Ombudsman)"},
    }
