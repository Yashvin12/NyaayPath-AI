"""
NyaayPath v2 — Banking / UPI / Financial Dispute Category Configuration

Covers: UPI Fraud, Account Freeze, Unauthorized Transactions.
Governing Law: RBI Ombudsman Scheme; Banking Regulation Act, 1949; IT Act, 2000.
"""

BANKING_CONFIG: dict = {
    "category": "banking",
    "label": "Banking / UPI / Financial Dispute",
    "subcategories": {
        "upi_fraud": {
            "label": "UPI Fraud / Unauthorized Transaction",
            "template_path": "v2/banking/upi_fraud/complaint.j2",
            "legal_theory": "unauthorized_electronic_transaction_bank_liability",
            "primary_statute": "RBI Circular on Customer Protection, 2017; IT Act, 2000 S.43A; Consumer Protection Act, 2019",
            "forum_resolver": "banking_ombudsman_or_consumer",
            "allowed_terms": [
                "upi", "transaction", "unauthorized", "fraud", "phishing", "otp",
                "bank", "account", "debit", "credit", "payment", "transfer",
                "beneficiary", "vpa", "gpay", "phonepe", "paytm", "bhim",
                "rbi", "banking ombudsman", "rbi circular", "customer protection",
                "chargeback", "reversal", "it act", "consumer protection act",
                "district commission", "cybercrime", "bank liability",
            ],
            "blocked_terms": [
                "tenant", "tenancy", "landlord", "rent", "security deposit",
                "rera", "builder", "allottee", "flat", "possession",
                "airline", "flight", "dgca", "boarding", "credit shell",
                "insurance policy", "insurer", "premium", "claim settlement",
                "salary", "wages", "employment", "termination",
                "manufacturing defect", "warranty", "service centre",
                "consumer commission" # only if going ombudsman route
            ],
        },
        "account_freeze": {
            "label": "Account Freeze / Banking Service Deficiency",
            "template_path": "v2/banking/upi_fraud/complaint.j2",  # reuse with different context
            "legal_theory": "deficiency_in_banking_service",
            "primary_statute": "Banking Regulation Act, 1949; RBI Ombudsman Scheme; Consumer Protection Act, 2019",
            "forum_resolver": "banking_ombudsman_or_consumer",
            "allowed_terms": [
                "bank", "account", "freeze", "blocked", "lien", "customer",
                "banking service", "rbi", "banking ombudsman", "banking regulation act",
                "consumer protection act", "district commission", "deficiency in service",
            ],
            "blocked_terms": [
                "tenant", "tenancy", "rent", "security deposit", "rera",
                "airline", "flight", "dgca", "insurance policy", "salary",
                "manufacturing defect", "warranty",
            ],
        },
    },
    "jurisdiction_sections": {
        "ombudsman": ("RBI Ombudsman", "RBI Integrated Ombudsman Scheme, 2021", None),
        "consumer": ("District Consumer Disputes Redressal Commission", "Consumer Protection Act, 2019", 5_000_000),
    },
    "limitation_days": 365,  # 1 year from cause of action for ombudsman
    "limitation_section": "RBI Integrated Ombudsman Scheme, 2021 — Clause 9",
    "default_reliefs": [
        "Reversal/restoration of the fraudulent transaction amount",
        "Compensation for mental agony and harassment",
        "Interest from the date of the unauthorized transaction",
        "Litigation costs",
    ],
}
