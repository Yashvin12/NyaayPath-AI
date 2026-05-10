"""
NyaayPath v2 — Section Pipeline (Single Call)

A structured orchestrator that delegates 4 sections to the AI via a strict prompt,
and constructs 4 sections deterministically, merging them into a complete draft dict.
"""

import json
import re
import logging
from app.utils.llm import generate_response, extract_json
from app.drafting.annexure_mapper import map_annexures, generate_annexures_text

log = logging.getLogger("section_pipeline")

# Chronology prompt rules — previously in chronology_engine.py (now inlined)
_CHRONOLOGY_RULES = """
RULE: CHRONOLOGICAL NARRATIVE (INDIAN PLEADING STYLE)
Transform the raw facts into a formal, chronological legal narrative.
- GOOD: "On 14 April 2026, the Complainant purchased..."
- BAD: "The user had an issue where..."
- Ensure dates are prominent.
- Maintain an objective, third-person perspective.
- Avoid emotional exaggeration (e.g., NEVER say "I was mentally tortured", say "causing mental agony and harassment to the Complainant").
"""


def build_deterministic_sections(case_data: dict, category_context: dict) -> dict:
    """
    Constructs the non-AI sections based on hard rules.
    """
    annexures = map_annexures(case_data.get("evidence", ""))
    
    # Verification
    complainant = case_data.get("complainant_name", "the Complainant").strip() or "the Complainant"
    loc = case_data.get("location", "the jurisdiction").strip() or "the jurisdiction"
    verification = (
        f"I, {complainant}, do hereby solemnly verify that the contents of "
        f"this document are true and correct to the best of my knowledge. "
        f"Verified at {loc}."
    )
    
    # Jurisdiction Note (Fallback if LLM doesn't do it well or to enforce rules)
    # The actual j2 template will place these. We return them so the final object matches schema.
    
    return {
        "annexures": [a["description"] for a in annexures],
        "annexure_objects": annexures,  # for internal use
        "verification": verification,
        "title": "Legal Document", # Overridden by template
        "jurisdiction": "As per category rules" # Overridden by template
    }

def run_ai_sections(case_data: dict, category_context: dict, annexures: list) -> dict:
    """
    Calls the LLM to generate the 4 narrative sections using category-specific constraints.
    """
    annexure_text = generate_annexures_text(annexures)
    
    allowed_terms = ", ".join(category_context.get("allowed_terms", []))
    blocked_terms = ", ".join(category_context.get("blocked_terms", []))
    
    amount = case_data.get("claim_amount", "")
    amount_str = f"₹{float(amount):,.0f}" if amount else "as applicable"
    
    prompt = f"""You are a senior Indian advocate drafting a formal legal document.

CATEGORY LOCKED: {category_context['category_label']} -> {category_context['subcategory_label']}
LEGAL THEORY: {category_context['legal_theory'].replace("_", " ").title()}
STATUTES: {category_context['primary_statute']}

CASE FACTS:
Complainant: {case_data.get('complainant_name', 'Complainant')}
Opposite Party: {case_data.get('company_name', 'Opposite Party')}
Amount: {amount_str}
Location: {case_data.get('location', '')}
Incident Date: {case_data.get('incident_date', '')}
Facts: {case_data.get('problem_description', case_data.get('description', ''))}
Relief Sought: {case_data.get('relief_sought', '')}

ANNEXURES AVAILABLE:
{annexure_text if annexure_text else "None"}

RULE: CHRONOLOGICAL NARRATIVE (INDIAN PLEADING STYLE)
Transform the raw facts into a formal, chronological legal narrative.
- GOOD: "On 14 April 2026, the Complainant purchased..."
- BAD: "The user had an issue where..."
- Ensure dates are prominent.
- Maintain an objective, third-person perspective.
- Avoid emotional exaggeration (e.g., NEVER say "I was mentally tortured", say "causing mental agony and harassment to the Complainant").

CRITICAL VOCABULARY RULES:
- MUST USE terms like: {allowed_terms}
- STRICTLY FORBIDDEN terms: {blocked_terms}
(Do not use forbidden terms even in the negative. Generation will fail if they appear.)

YOUR TASK:
Generate 4 specific sections for the document.
1. facts_of_case: 4-6 paragraphs. Chronological narrative. Reference annexures (e.g. "Annexure-A") inline naturally.
2. deficiency_analysis: 2-3 paragraphs explaining exactly how the Opposing Party violated the specific statutes mentioned above.
3. pre_litigation_efforts: 1-2 paragraphs detailing notices or follow-ups done before filing.
4. relief_framing: Format the relief sought into a formal numbered list (array of strings). Use the user's Relief Sought, plus standard legal reliefs (interest, costs, compensation).

Return ONLY a valid JSON object. Do not include any introductory text, markdown formatting, or explanations. The response must start with '{' and end with '}'.
Must match this exact schema:
{{
  "facts_of_case": "...",
  "deficiency_analysis": "...",
  "pre_litigation_efforts": "...",
  "relief_framing": ["...", "..."]
}}
"""
    res = generate_response(prompt)
    raw_text = res.get("text", "")
    model_used = res.get("model", "unknown")
    
    try:
        draft = extract_json(raw_text)
        draft["_model"] = model_used
        return draft
    except Exception as e:
        log.error(f"[Section Pipeline] Failed to parse LLM JSON: {e}")
        log.error(f"[Section Pipeline] Raw LLM output causing error: \n{raw_text}")
        raise RuntimeError("Failed to generate AI sections due to malformed output.")

def generate_draft_data(case_data: dict, category_context: dict) -> dict:
    """
    Orchestrates the creation of the full dictionary needed by the Jinja2 templates.
    Combines AI output and deterministic output.
    """
    deterministic = build_deterministic_sections(case_data, category_context)
    ai_sections = run_ai_sections(case_data, category_context, deterministic["annexure_objects"])
    
    # Merge
    draft = {
        "title": deterministic["title"],
        "jurisdiction": deterministic["jurisdiction"],
        "parties": {
            "complainant": case_data.get("complainant_name", "Complainant"),
            "opposite_party": case_data.get("company_name", "Opposite Party"),
        },
        "facts_of_case": ai_sections.get("facts_of_case", ""),
        "details_of_dispute": ai_sections.get("deficiency_analysis", ""),
        "pre_litigation_efforts": ai_sections.get("pre_litigation_efforts", ""),
        "annexures": deterministic["annexures"],
        "prayer": ai_sections.get("relief_framing", []),
        "verification": deterministic["verification"],
        "_model": ai_sections.get("_model", "unknown")
    }
    
    return draft
