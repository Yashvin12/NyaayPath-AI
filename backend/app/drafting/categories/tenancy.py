"""
NyaayPath v2 — Tenancy / Rental Dispute Category Configuration

Covers: Security Deposit Recovery, Illegal Eviction.
Governing Law: State Rent Control Acts; Transfer of Property Act, 1882.
"""

TENANCY_CONFIG: dict = {
    "category": "tenancy",
    "label": "Tenancy / Rental Dispute",
    "subcategories": {
        "deposit_recovery": {
            "label": "Security Deposit Recovery",
            "template_path": "v2/tenancy/deposit_recovery/notice.j2",
            "legal_theory": "wrongful_retention_of_security_deposit",
            "primary_statute": "Transfer of Property Act, 1882; State Rent Control Act",
            "forum_resolver": "rent_controller",
            "allowed_terms": [
                "tenant", "tenancy", "landlord", "rent", "security deposit", "deposit",
                "leave and licence", "licence fee", "possession", "vacation", "premises",
                "rental agreement", "tenancy agreement", "lessor", "lessee",
                "wear and tear", "deduction", "refund of deposit", "legal notice",
                "rent controller", "civil court", "transfer of property act",
                "state rent control act",
            ],
            "blocked_terms": [
                "consumer commission", "district commission", "edaakhil", "cpa 2019",
                "section 35", "manufacturing defect", "warranty", "defective goods",
                "airline", "flight", "dgca", "credit shell", "boarding",
                "upi fraud", "otp", "phishing", "bank fraud",
                "insurance policy", "insurer", "premium", "claim settlement",
                "salary", "wages", "employment", "termination", "pf", "gratuity",
                "rera", "builder", "allottee", "promoter", "completion certificate",
            ],
        },
        "illegal_eviction": {
            "label": "Illegal Eviction / Harassment",
            "template_path": "v2/tenancy/illegal_eviction/notice.j2",
            "legal_theory": "wrongful_eviction_and_harassment",
            "primary_statute": "Transfer of Property Act, 1882; State Rent Control Act; IPC Section 441",
            "forum_resolver": "rent_controller",
            "allowed_terms": [
                "tenant", "tenancy", "landlord", "eviction", "possession", "premises",
                "harassment", "forcible entry", "rent control", "tenancy rights",
                "lessor", "lessee", "licence", "lock change", "essential services",
                "rent controller", "civil court", "state rent control act",
                "transfer of property act", "ipc section 441",
            ],
            "blocked_terms": [
                "consumer commission", "edaakhil", "manufacturing defect", "warranty",
                "airline", "flight", "dgca", "upi fraud", "insurance", "salary",
                "rera", "builder", "possession date", "completion certificate",
            ],
        },
    },
    "jurisdiction_sections": {
        "primary": ("Rent Controller / Civil Court", "State Rent Control Act", None),
    },
    "limitation_days": 365 * 3,  # 3 years under Limitation Act
    "limitation_section": "Article 58, Limitation Act, 1963",
    "default_reliefs": [
        "Return of security deposit with interest",
        "Compensation for harassment",
        "Litigation costs",
    ],
}
