"""
NyaayPath — Workflow Registry

Central routing table mapping case_type → workflow module.
Every domain (Consumer, Property, Criminal, etc.) is a self-contained
module in app/workflows/. This registry is the ONLY place that knows
which module handles which case type.

Usage:
    from app.workflows.registry import get_workflow_plan, get_workflow_meta
    plan = get_workflow_plan(case)          # full GPS plan for a Case ORM object
    meta = get_workflow_meta("TENANCY_RENTAL")  # metadata for frontend display
"""

from typing import Any
import logging

log = logging.getLogger("workflow_registry")

# ---------------------------------------------------------------------------
# Registry — maps case_type → workflow module
# ---------------------------------------------------------------------------
# Import all domain modules
from app.workflows import consumer, property, criminal, tenancy, employment, banking, insurance, medical

_REGISTRY: dict[str, Any] = {
    # Consumer Protection Act, 2019
    "CONSUMER_DISPUTE":          consumer,
    "EDUCATION_DISPUTE":         consumer,   # Consumer Commission applicable
    # Property
    "PROPERTY_DISPUTE":          property,
    # Criminal / Fraud / Cyber
    "CRIMINAL_SCAM_FRAUD":       criminal,
    "CYBERCRIME":                criminal,
    # Tenancy / Rental
    "TENANCY_RENTAL":            tenancy,
    # Employment
    "EMPLOYMENT_LABOUR":         employment,
    # Banking & Financial
    "BANKING_FINANCIAL":         banking,
    # Insurance
    "INSURANCE_DISPUTE":         insurance,
    # Medical Negligence
    "MEDICAL_NEGLIGENCE":        medical,
    # Fallbacks — use consumer module for now (most similar forum)
    "CONTRACT_TORT":             consumer,
    "FAMILY_SUCCESSION":         consumer,
    "GOVERNMENT_PUBLIC_RIGHTS":  consumer,
    "OTHER":                     consumer,
}

# ---------------------------------------------------------------------------
# Metadata table — for frontend display and API responses
# ---------------------------------------------------------------------------
_META: dict[str, dict] = {
    "CONSUMER_DISPUTE": {
        "label": "Consumer Dispute",
        "icon": "ShoppingBag",
        "description": "Defective products, poor service, e-commerce fraud, unfair trade practices",
        "forum": "Consumer Commission (eDaakhil)",
        "color": "orange",
        "templates": ["complaint", "legal_notice"],
        "primary_template": "complaint",
    },
    "PROPERTY_DISPUTE": {
        "label": "Property Dispute",
        "icon": "Home",
        "description": "Builder delays, RERA violations, title disputes, illegal possession",
        "forum": "RERA Authority / Civil Court",
        "color": "amber",
        "templates": ["property_legal_notice"],
        "primary_template": "property_legal_notice",
    },
    "CRIMINAL_SCAM_FRAUD": {
        "label": "Scam / Fraud",
        "icon": "AlertTriangle",
        "description": "Online fraud, investment scams, cheating, financial fraud",
        "forum": "Police / Cyber Cell / Magistrate",
        "color": "red",
        "templates": ["police_complaint", "cybercrime_complaint"],
        "primary_template": "police_complaint",
    },
    "CYBERCRIME": {
        "label": "Cybercrime",
        "icon": "Shield",
        "description": "Hacking, data theft, morphed images, online harassment, identity theft",
        "forum": "Cyber Crime Cell / Police",
        "color": "red",
        "templates": ["cybercrime_complaint"],
        "primary_template": "cybercrime_complaint",
    },
    "TENANCY_RENTAL": {
        "label": "Tenancy / Rental",
        "icon": "Key",
        "description": "Security deposit disputes, illegal eviction, rent increase, lease violations",
        "forum": "Rent Controller / Civil Court",
        "color": "teal",
        "templates": ["tenant_notice", "eviction_notice"],
        "primary_template": "tenant_notice",
    },
    "EMPLOYMENT_LABOUR": {
        "label": "Employment / Labour",
        "icon": "Briefcase",
        "description": "Salary disputes, wrongful termination, PF default, workplace harassment",
        "forum": "Labour Commissioner / Labour Court",
        "color": "blue",
        "templates": ["salary_recovery_notice", "wrongful_termination_notice"],
        "primary_template": "salary_recovery_notice",
    },
    "BANKING_FINANCIAL": {
        "label": "Banking / Financial",
        "icon": "CreditCard",
        "description": "Unauthorised debits, UPI fraud, account freeze, loan disputes",
        "forum": "RBI Banking Ombudsman / Consumer Commission",
        "color": "indigo",
        "templates": ["general_legal_notice"],
        "primary_template": "general_legal_notice",
    },
    "INSURANCE_DISPUTE": {
        "label": "Insurance Claims",
        "icon": "FileCheck",
        "description": "Claim rejection, partial settlement, policy mis-selling, delay in payment",
        "forum": "IRDAI Insurance Ombudsman / Consumer Commission",
        "color": "purple",
        "templates": ["general_legal_notice"],
        "primary_template": "general_legal_notice",
    },
    "MEDICAL_NEGLIGENCE": {
        "label": "Medical Negligence",
        "icon": "Heart",
        "description": "Wrong treatment, surgical errors, delayed diagnosis, hospital overcharging",
        "forum": "Consumer Commission / Medical Council",
        "color": "rose",
        "templates": ["general_legal_notice"],
        "primary_template": "general_legal_notice",
    },
    "CONTRACT_TORT": {
        "label": "Contract & Tort",
        "icon": "FileText",
        "description": "Breach of contract, business disputes, professional negligence",
        "forum": "Civil Court",
        "color": "neutral",
        "templates": ["general_legal_notice"],
        "primary_template": "general_legal_notice",
    },
    "FAMILY_SUCCESSION": {
        "label": "Family & Succession",
        "icon": "Users",
        "description": "Inheritance disputes, succession certificates, family property division",
        "forum": "Family Court / Civil Court",
        "color": "pink",
        "templates": ["general_legal_notice"],
        "primary_template": "general_legal_notice",
    },
    "GOVERNMENT_PUBLIC_RIGHTS": {
        "label": "Government / RTI",
        "icon": "Globe",
        "description": "RTI applications, government corruption, public authority disputes",
        "forum": "High Court / Administrative Tribunal",
        "color": "green",
        "templates": ["general_legal_notice"],
        "primary_template": "general_legal_notice",
    },
    "EDUCATION_DISPUTE": {
        "label": "Education Dispute",
        "icon": "BookOpen",
        "description": "Fee refund, admission fraud, fake university, academic disputes",
        "forum": "Consumer Commission / University Tribunal",
        "color": "yellow",
        "templates": ["complaint", "general_legal_notice"],
        "primary_template": "complaint",
    },
    "OTHER": {
        "label": "Other",
        "icon": "HelpCircle",
        "description": "Other legal matters not covered by the above categories",
        "forum": "Civil Court",
        "color": "neutral",
        "templates": ["general_legal_notice"],
        "primary_template": "general_legal_notice",
    },
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_workflow_plan(case: Any) -> dict:
    """
    Route a Case ORM object to the correct workflow module and build a
    full, personalized GPS procedure plan.

    Falls back to the consumer module if the case_type is unknown.

    Args:
        case: SQLAlchemy Case ORM object with attributes:
              category, claim_amount, incident_date, location, etc.

    Returns:
        Full procedure plan dict as returned by the workflow module's build_plan().
    """
    raw_category = getattr(case, "category", None) or "CONSUMER_DISPUTE"
    # Normalise: strip whitespace, uppercase, replace spaces with underscores
    category = raw_category.strip().upper().replace(" ", "_").replace("-", "_")

    module = _REGISTRY.get(category)
    if module is None:
        log.warning("[Registry] Unknown case category '%s', falling back to consumer workflow", category)
        module = consumer

    log.info("[Registry] Routing case %s (category=%s) → %s", getattr(case, "id", "?"), category, module.__name__)
    return module.build_plan(case)


def get_workflow_meta(case_type: str) -> dict:
    """
    Return display metadata for a given case type.
    Used by the frontend's category selector and dashboard.

    Args:
        case_type: One of the 14 valid case type identifiers.

    Returns:
        dict with label, icon, description, forum, color, templates.
    """
    key = case_type.strip().upper().replace(" ", "_").replace("-", "_")
    return _META.get(key, _META["OTHER"])


def list_all_workflows() -> list[dict]:
    """
    Return metadata for all registered case types.
    Used by GET /api/workflow/categories.
    """
    return [
        {"case_type": key, **meta}
        for key, meta in _META.items()
    ]


def get_primary_template(case_type: str) -> str:
    """Return the primary document template name for a case type."""
    meta = get_workflow_meta(case_type)
    return meta.get("primary_template", "general_legal_notice")


def get_available_templates(case_type: str) -> list[str]:
    """Return all available template names for a case type."""
    meta = get_workflow_meta(case_type)
    return meta.get("templates", ["general_legal_notice"])
