"""
NyaayPath — AI Complaint Drafting Service

Transforms raw case data (from the PostgreSQL Case row) into a
professionally structured consumer court complaint using the Gemini/Groq
LLM pipeline already used by the agent.

Returns a parsed dict matching the ComplaintDraft schema:
  {
    "title":        str,
    "jurisdiction": str,
    "parties":      {"complainant": str, "opposite_party": str},
    "facts":        str,
    "grounds":      str,
    "relief":       [str, str, str]
  }
"""

import json
import logging
import re
from typing import Optional

log = logging.getLogger("ai_complaint")

# ---------------------------------------------------------------------------
# Jurisdiction helper
# ---------------------------------------------------------------------------
def _determine_jurisdiction(claim_amount: Optional[float]) -> str:
    if not claim_amount:
        return "District Consumer Disputes Redressal Commission"
    if claim_amount <= 5_000_000:          # ≤ ₹50 lakh
        return "District Consumer Disputes Redressal Commission"
    elif claim_amount <= 20_000_000:       # ₹50 lakh – ₹2 crore
        return "State Consumer Disputes Redressal Commission"
    else:                                  # > ₹2 crore
        return "National Consumer Disputes Redressal Commission"


# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------
def _build_prompt(case_data: dict) -> str:
    amount_str = (
        f"₹{float(case_data['claim_amount']):,.0f}"
        if case_data.get("claim_amount")
        else "not specified"
    )
    jurisdiction = _determine_jurisdiction(case_data.get("claim_amount"))

    return f"""You are an expert Indian consumer court lawyer drafting a formal legal complaint under the Consumer Protection Act, 2019.

Transform the following raw case data into a legally sound, structured, and professional complaint.

## CASE DATA (JSON)
{{
  "complainant_name": "{case_data.get('complainant_name', 'The Complainant')}",
  "company_name": "{case_data.get('company_name', 'The Opposite Party')}",
  "claim_amount": "{amount_str}",
  "incident_date": "{case_data.get('incident_date', 'date unknown')}",
  "location": "{case_data.get('location', 'India')}",
  "problem_description": "{case_data.get('problem_description', case_data.get('description', ''))}",
  "evidence": "{case_data.get('evidence', 'None specified')}",
  "relief_sought": "{case_data.get('relief_sought', 'Full Refund')}"
}}

## STRICT RULES
1. Use formal legal tone (clear, precise)
2. DO NOT invent facts — only use what is provided above
3. DO NOT hallucinate laws or section numbers beyond Consumer Protection Act basics
4. Improve clarity, grammar, and structure of descriptions
5. Keep it realistic — this must be acceptable by a judge
6. Jurisdiction is already determined: {jurisdiction}

## MANDATORY OUTPUT FORMAT
Return ONLY valid JSON — no markdown fences, no explanations, no extra text.

{{
  "title": "Complaint under Section 35 of the Consumer Protection Act, 2019",
  "jurisdiction": "{jurisdiction}",
  "parties": {{
    "complainant": "{case_data.get('complainant_name', 'The Complainant')}",
    "opposite_party": "{case_data.get('company_name', 'The Opposite Party')}"
  }},
  "facts": "<A structured 3-4 paragraph legal narrative covering: (1) purchase details, (2) problem encountered, (3) actions taken, (4) company response. Expand the user description into professional legal language.>",
  "grounds": "<2-3 concise legal grounds such as deficiency in service, defective goods, unfair trade practice, citing Section 2(10) or Section 2(11) of CPA 2019 where applicable.>",
  "relief": [
    "Direct the Opposite Party to refund the full amount of {amount_str} paid by the Complainant",
    "Award compensation of ₹<10-25% of claim, reasonable> for mental agony and harassment",
    "Award litigation costs of ₹<2,000–10,000 range> to the Complainant"
  ]
}}
"""


# ---------------------------------------------------------------------------
# JSON extractor — strips any accidental markdown wrappers
# ---------------------------------------------------------------------------
def _extract_json(raw: str) -> dict:
    # Strip ```json ... ``` if the model wrapped it
    cleaned = re.sub(r"```(?:json)?", "", raw).replace("```", "").strip()
    return json.loads(cleaned)


# ---------------------------------------------------------------------------
# Public function
# ---------------------------------------------------------------------------
def generate_ai_complaint_draft(case_data: dict) -> dict:
    """
    Use the Gemini/Groq LLM to draft a structured consumer complaint.

    Args:
        case_data: dict with keys from the Case model + raw_data blob.

    Returns:
        dict with keys: title, jurisdiction, parties, facts, grounds, relief
    """
    from app.utils.llm import generate_response  # avoid circular at module level

    prompt = _build_prompt(case_data)
    log.info("[AI Complaint] Sending draft request to LLM...")

    try:
        result = generate_response(prompt)
        raw_text = result.get("text", "")
        model_used = result.get("model", "unknown")
        log.info("[AI Complaint] Draft received from model: %s", model_used)

        draft = _extract_json(raw_text)

        # Validate required keys
        required = {"title", "jurisdiction", "parties", "facts", "grounds", "relief"}
        missing = required - set(draft.keys())
        if missing:
            raise ValueError(f"LLM response missing keys: {missing}")

        draft["_model"] = model_used
        return draft

    except json.JSONDecodeError as e:
        log.error("[AI Complaint] Failed to parse LLM JSON: %s", e)
        raise RuntimeError("The AI returned a malformed response. Please try again.")
    except Exception as e:
        log.error("[AI Complaint] Draft generation failed: %s", e)
        raise
