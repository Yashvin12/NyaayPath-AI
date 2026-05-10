"""
NyaayPath v2 — Insurance Claim Dispute Category Configuration

Covers: Claim Rejection, Delayed Settlement, Mis-selling.
Governing Law: Insurance Act, 1938; IRDAI Regulations; Consumer Protection Act, 2019.
"""

INSURANCE_CONFIG: dict = {
    "category": "insurance",
    "label": "Insurance Claim Dispute",
    "subcategories": {
        "claim_rejection": {
            "label": "Insurance Claim Rejection / Delayed Settlement",
            "template_path": "v2/insurance/claim_rejection/complaint.j2",
            "legal_theory": "wrongful_repudiation_of_insurance_claim",
            "primary_statute": "Insurance Act, 1938; IRDAI Regulations; Consumer Protection Act, 2019",
            "forum_resolver": "insurance_ombudsman_or_consumer",
            "allowed_terms": [
                "insurance", "insurer", "insured", "policyholder", "policy",
                "premium", "claim", "settlement", "repudiation", "rejection",
                "coverage", "exclusion clause", "sum assured", "IDV",
                "health insurance", "life insurance", "motor insurance",
                "general insurance", "irdai", "insurance ombudsman",
                "consumer protection act", "district commission",
                "deficiency in service", "section 45", "insurance act",
            ],
            "blocked_terms": [
                "tenant", "tenancy", "landlord", "rent", "security deposit",
                "rera", "builder", "allottee", "flat", "possession",
                "airline", "flight", "dgca", "boarding", "credit shell",
                "upi", "bank fraud", "otp", "account freeze",
                "salary", "wages", "employment", "termination", "pf",
                "manufacturing defect", "warranty", "service centre",
            ],
        },
    },
    "jurisdiction_sections": {
        "ombudsman": ("Insurance Ombudsman", "Insurance Ombudsman Rules, 2017", None),
        "consumer": ("District Consumer Disputes Redressal Commission", "Consumer Protection Act, 2019", 5_000_000),
    },
    "limitation_days": 365,  # 1 year for ombudsman
    "limitation_section": "Insurance Ombudsman Rules, 2017 — Rule 14",
    "default_reliefs": [
        "Settlement of insurance claim for the full sum assured / IDV",
        "Interest on the delayed claim amount at 9% per annum",
        "Compensation for mental agony",
        "Litigation costs",
    ],
}
