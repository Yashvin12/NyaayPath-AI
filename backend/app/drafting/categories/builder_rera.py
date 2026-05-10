"""
NyaayPath v2 — Builder / RERA Delay Category Configuration

Covers: Builder Delay in Possession, RERA Violations.
Governing Law: Real Estate (Regulation and Development) Act, 2016.
"""

BUILDER_RERA_CONFIG: dict = {
    "category": "builder_rera",
    "label": "Builder / RERA Delay",
    "subcategories": {
        "delay": {
            "label": "Delay in Possession / RERA Violation",
            "template_path": "v2/builder_rera/delay/complaint.j2",
            "legal_theory": "failure_to_handover_possession_rera",
            "primary_statute": "Real Estate (Regulation and Development) Act, 2016; Consumer Protection Act, 2019",
            "forum_resolver": "rera_authority",
            "allowed_terms": [
                "builder", "promoter", "allottee", "rera", "possession", "flat", "unit",
                "agreement for sale", "sale agreement", "completion certificate",
                "occupancy certificate", "delay", "handover", "apartment", "project",
                "registered project", "rera registration", "section 18 rera",
                "section 31 rera", "real estate act", "state rera authority",
                "compensation for delay", "interest on delay", "refund",
                "consumer commission", "consumer protection act",
            ],
            "blocked_terms": [
                "tenant", "tenancy", "landlord", "security deposit", "rent",
                "airline", "flight", "dgca", "upi fraud", "otp", "phishing",
                "insurance policy", "insurer", "premium", "claim settlement",
                "salary", "wages", "employment", "termination", "pf",
                "manufacturing defect", "warranty", "service centre",
            ],
        },
    },
    "jurisdiction_sections": {
        "primary": ("State RERA Authority", "Section 31, RERA 2016", None),
        "consumer": ("Consumer Disputes Redressal Commission", "Consumer Protection Act, 2019", None),
    },
    "limitation_days": 365 * 3,
    "limitation_section": "Section 71, Real Estate (Regulation and Development) Act, 2016",
    "default_reliefs": [
        "Possession of the unit OR refund of the entire amount paid with interest",
        "Compensation for delay in possession at 10.85% per annum (SBI MCLR)",
        "Compensation for mental agony",
        "Litigation costs",
    ],
}
