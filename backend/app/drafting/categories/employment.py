"""
NyaayPath v2 — Employment / Salary / PF Dispute Category Configuration

Covers: Salary Default, Wrongful Termination.
Governing Law: Payment of Wages Act, 1936; Industrial Disputes Act, 1947; EPF Act, 1952.
"""

EMPLOYMENT_CONFIG: dict = {
    "category": "employment",
    "label": "Employment / Salary / PF Dispute",
    "subcategories": {
        "salary_default": {
            "label": "Salary Default / Non-payment of Dues",
            "template_path": "v2/employment/salary_default/notice.j2",
            "legal_theory": "non_payment_of_earned_wages_and_dues",
            "primary_statute": "Payment of Wages Act, 1936; Industrial Disputes Act, 1947",
            "forum_resolver": "labour_commissioner",
            "allowed_terms": [
                "employee", "employer", "salary", "wages", "dues", "arrears",
                "notice period", "full and final settlement", "fnf", "pf", "gratuity",
                "epf", "resignation", "relieving letter", "experience letter",
                "offer letter", "appointment letter", "labour court", "labour commissioner",
                "payment of wages act", "industrial disputes act", "workman",
                "compensation", "interest", "legal notice", "statutory dues",
            ],
            "blocked_terms": [
                "tenant", "tenancy", "rent", "landlord", "security deposit",
                "rera", "builder", "flat", "possession",
                "airline", "flight", "dgca", "boarding",
                "upi", "bank fraud", "otp", "phishing",
                "insurance policy", "insurer", "premium",
                "consumer commission", "deficiency in service", "manufacturing defect",
            ],
        },
        "wrongful_termination": {
            "label": "Wrongful Termination / Illegal Retrenchment",
            "template_path": "v2/employment/wrongful_termination/notice.j2",
            "legal_theory": "illegal_termination_and_breach_of_contract",
            "primary_statute": "Industrial Disputes Act, 1947; State Shops and Establishments Act",
            "forum_resolver": "labour_court_or_civil",
            "allowed_terms": [
                "employee", "employer", "termination", "dismissal", "retrenchment",
                "notice period", "severance", "illegal termination", "wrongful termination",
                "breach of contract", "employment contract", "labour court",
                "industrial disputes act", "shops and establishments act",
                "reinstatement", "back wages", "show cause notice", "disciplinary",
                "legal notice", "statutory dues",
            ],
            "blocked_terms": [
                "tenant", "tenancy", "rent", "landlord", "security deposit",
                "rera", "builder", "flat", "possession",
                "airline", "flight", "dgca", "boarding",
                "upi", "bank fraud", "otp", "phishing",
                "insurance policy", "insurer", "premium",
                "consumer commission", "deficiency in service", "manufacturing defect",
            ],
        },
    },
    "jurisdiction_sections": {
        "labour": ("Labour Commissioner / Labour Court", "Industrial Disputes Act, 1947", None),
        "civil": ("Civil Court", "Code of Civil Procedure, 1908", None),
    },
    "limitation_days": 1095,  # 3 years
    "limitation_section": "Article 7, Limitation Act, 1963",
    "default_reliefs": [
        "Payment of outstanding salary and statutory dues",
        "Issuance of relieving letter and experience certificate",
        "Interest at 18% per annum on the delayed payment",
        "Litigation costs",
    ],
}
