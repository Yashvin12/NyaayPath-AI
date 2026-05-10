"""
NyaayPath v2 — Deterministic Legal Classifier.

Replaces the fuzzy matching of v1 with hard keyword rules and LLM fallback.
Outputs a locked category, subcategory, and legal theory for the v2 drafting pipeline.
"""

import logging
from typing import Optional
from app.utils.llm import generate_response, extract_json
from app.drafting.categories import get_category_config, CATEGORY_REGISTRY

log = logging.getLogger("classifier_v2")

def _deterministic_match(text: str) -> Optional[tuple[str, str]]:
    """
    Hard keyword matching for subcategories.
    Returns (category, subcategory) or None.
    """
    text = text.lower()
    
    # 1. Tenancy
    if any(k in text for k in ["deposit", "security deposit", "refund of deposit"]) and any(k in text for k in ["rent", "tenant", "landlord", "leave and licence"]):
        return "tenancy", "deposit_recovery"
    if any(k in text for k in ["evict", "lock out", "force out", "harass"]) and any(k in text for k in ["rent", "tenant", "landlord"]):
        return "tenancy", "illegal_eviction"
        
    # 2. Builder / RERA
    if any(k in text for k in ["rera", "builder", "developer", "possession", "flat delay"]):
        return "builder_rera", "delay"
        
    # 3. Banking / UPI
    if any(k in text for k in ["upi", "otp", "phishing", "unauthorized transaction", "fraud transaction", "money deducted"]):
        return "banking", "upi_fraud"
    if any(k in text for k in ["account freeze", "bank account blocked", "lien"]):
        return "banking", "account_freeze"
        
    # 4. Employment
    if any(k in text for k in ["salary", "wages", "pf", "full and final", "fnf", "relieving letter"]):
        return "employment", "salary_default"
    if any(k in text for k in ["terminate", "fired", "laid off", "retrench", "dismissed"]):
        return "employment", "wrongful_termination"
        
    # 5. Insurance
    if any(k in text for k in ["insurance", "mediclaim", "claim reject", "claim repudiated", "insurer"]):
        return "insurance", "claim_rejection"
        
    # 6. Consumer (fallback for goods/services)
    if any(k in text for k in ["flight", "airline", "indigo", "air india", "dgca", "ticket cancel"]):
        return "consumer", "airline_refund"
    if any(k in text for k in ["amazon", "flipkart", "myntra", "meesho", "ecommerce", "online order"]):
        return "consumer", "ecommerce"
    if any(k in text for k in ["defect", "warranty", "repair", "service centre", "product broken"]):
        return "consumer", "defective_product"
    if any(k in text for k in ["service", "deficiency", "customer care"]):
        return "consumer", "service_deficiency"
        
    return None

def _llm_fallback(text: str) -> tuple[str, str]:
    """If deterministic fails, ask the LLM to pick exactly one subcategory."""
    options = [
        f"- {cat_name}/{sub_name} ({sub_cfg['label']})"
        for cat_name, cat_cfg in CATEGORY_REGISTRY.items()
        for sub_name, sub_cfg in cat_cfg.get("subcategories", {}).items()
    ]
    options_str = "\n".join(options)

    prompt = f"""You are a legal intake routing engine.
Analyze the user's issue and classify it into EXACTLY ONE of the supported category/subcategory pairs.

USER'S ISSUE:
"{text}"

SUPPORTED CATEGORIES:
{options_str}

Respond with ONLY a valid JSON object in this format:
{{
  "category": "<category>",
  "subcategory": "<subcategory>"
}}

If the issue doesn't fit neatly into any, pick the closest consumer/service_deficiency.
"""
    try:
        res = generate_response(prompt)
        data = extract_json(res.get("text", ""))
        cat = data.get("category")
        sub = data.get("subcategory")
        if cat in CATEGORY_REGISTRY and sub in CATEGORY_REGISTRY[cat]["subcategories"]:
            return cat, sub
    except Exception as e:
        log.warning(f"LLM fallback classifier failed: {e}")

    # Absolute fallback
    return "consumer", "service_deficiency"

def classify_for_drafting(case_data: dict) -> dict:
    """
    Produce the locked category context for Phase 2–10.
    """
    text = f"{case_data.get('category', '')} {case_data.get('description', '')} {case_data.get('problem_description', '')}"
    
    match = _deterministic_match(text)
    if match:
        cat, sub = match
        method = "deterministic"
    else:
        cat, sub = _llm_fallback(text)
        method = "llm_fallback"
        
    cat_cfg = get_category_config(cat)
    sub_cfg = cat_cfg["subcategories"][sub]
    
    log.info(f"[Classifier v2] Locked {cat}/{sub} via {method}.")
    
    return {
        "locked": True,
        "category": cat,
        "subcategory": sub,
        "category_label": cat_cfg["label"],
        "subcategory_label": sub_cfg["label"],
        "template_path": sub_cfg["template_path"],
        "legal_theory": sub_cfg["legal_theory"],
        "primary_statute": sub_cfg["primary_statute"],
        "allowed_terms": sub_cfg.get("allowed_terms", []),
        "blocked_terms": sub_cfg.get("blocked_terms", []),
        "forum_resolver": sub_cfg.get("forum_resolver"),
        "default_reliefs": cat_cfg.get("default_reliefs", []),
        "classification_method": method
    }
