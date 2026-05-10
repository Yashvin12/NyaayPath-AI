"""
NyaayPath v2 — Consumer Dispute Category Configuration

Covers: Defective Product, Airline Refund, E-Commerce, Service Deficiency.
Governing Law: Consumer Protection Act, 2019.
"""

CONSUMER_CONFIG: dict = {
    "category": "consumer",
    "label": "Consumer Dispute",
    "subcategories": {
        "defective_product": {
            "label": "Defective Product",
            "template_path": "v2/consumer/defective_product/complaint.j2",
            "legal_theory": "deficiency_in_service_and_manufacturing_defect",
            "primary_statute": "Consumer Protection Act, 2019",
            "forum_resolver": "cpa_pecuniary",  # uses claim amount to pick District/State/National
            "allowed_terms": [
                "defective", "manufacturing defect", "product", "goods", "warranty",
                "repair", "replacement", "service centre", "invoice", "bill",
                "consumer", "complainant", "opposite party", "deficiency in service",
                "unfair trade practice", "district commission", "state commission",
                "national commission", "eDaakhil", "section 35", "section 2(11)",
                "section 2(10)", "section 2(47)", "section 34", "section 47",
                "consumer protection act", "cpa 2019", "annexure",
            ],
            "blocked_terms": [
                "tenant", "tenancy", "landlord", "rent", "lease", "security deposit",
                "eviction", "possession", "wear and tear", "leave and licence",
                "rera", "builder", "allottee", "promoter", "flat", "possession date",
                "upi", "bank fraud", "phishing", "otp fraud", "account freeze",
                "insurance policy", "claim settlement", "premium", "insurer",
                "salary", "wages", "employment", "termination", "pf", "gratuity",
                "flight", "airline", "cancellation", "boarding", "dgca", "credit shell",
            ],
        },
        "airline_refund": {
            "label": "Airline Refund / Flight Cancellation",
            "template_path": "v2/consumer/airline_refund/complaint.j2",
            "legal_theory": "deficiency_in_air_carriage_service",
            "primary_statute": "Consumer Protection Act, 2019; DGCA Civil Aviation Requirements",
            "forum_resolver": "cpa_pecuniary",
            "allowed_terms": [
                "flight", "airline", "cancellation", "boarding", "dgca", "credit shell",
                "refund", "ticket", "air carriage", "passenger", "pnr", "booking",
                "travel itinerary", "air ticket", "departure", "arrival", "delay",
                "consumer", "complainant", "opposite party", "deficiency in service",
                "unfair trade practice", "consumer protection act", "cpa 2019",
                "district commission", "state commission", "section 35",
                "civil aviation requirements", "car", "air transport",
            ],
            "blocked_terms": [
                "tenant", "tenancy", "landlord", "rent", "security deposit", "eviction",
                "rera", "builder", "allottee", "flat", "possession",
                "upi", "bank fraud", "otp", "account freeze",
                "insurance policy", "insurer", "premium",
                "salary", "wages", "employment", "termination",
                "manufacturing defect", "warranty", "service centre",
            ],
        },
        "ecommerce": {
            "label": "E-Commerce Dispute",
            "template_path": "v2/consumer/ecommerce/complaint.j2",
            "legal_theory": "deficiency_in_service_ecommerce",
            "primary_statute": "Consumer Protection Act, 2019; Consumer Protection (E-Commerce) Rules, 2020",
            "forum_resolver": "cpa_pecuniary",
            "allowed_terms": [
                "order", "delivery", "platform", "seller", "marketplace", "return",
                "refund", "product", "listing", "e-commerce", "online purchase",
                "consumer", "deficiency in service", "unfair trade practice",
                "consumer protection act", "e-commerce rules", "section 35",
                "district commission", "fake product", "counterfeit",
            ],
            "blocked_terms": [
                "tenant", "tenancy", "rent", "landlord", "security deposit",
                "rera", "builder", "flight", "airline", "dgca",
                "upi fraud", "otp", "insurance", "salary", "employment",
            ],
        },
        "service_deficiency": {
            "label": "Service Deficiency",
            "template_path": "v2/consumer/service_deficiency/complaint.j2",
            "legal_theory": "deficiency_in_service",
            "primary_statute": "Consumer Protection Act, 2019",
            "forum_resolver": "cpa_pecuniary",
            "allowed_terms": [
                "service", "deficiency", "service provider", "consumer", "complainant",
                "consumer protection act", "section 35", "section 2(11)",
                "unfair trade practice", "district commission",
            ],
            "blocked_terms": [
                "tenant", "tenancy", "rent", "landlord", "security deposit",
                "rera", "builder", "flight", "airline", "upi fraud",
                "insurance policy", "salary", "employment", "manufacturing defect",
            ],
        },
    },
    "jurisdiction_sections": {
        "district": ("District Consumer Disputes Redressal Commission", "Section 34", 5_000_000),
        "state": ("State Consumer Disputes Redressal Commission", "Section 47", 20_000_000),
        "national": ("National Consumer Disputes Redressal Commission", "Section 58", None),
    },
    "limitation_days": 730,
    "limitation_section": "Section 69, Consumer Protection Act, 2019",
    "court_fee_table": [
        (500_000, "₹200"),
        (1_000_000, "₹400"),
        (2_000_000, "₹1,000"),
        (5_000_000, "₹2,000"),
        (10_000_000, "₹4,000"),
        (20_000_000, "₹5,000"),
    ],
    "default_reliefs": [
        "Refund of the consideration amount",
        "Compensation for mental agony and harassment",
        "Litigation costs",
        "Interest at 9% per annum from the date of cause of action",
    ],
    "filing_portal": "https://edaakhil.nic.in",
}
