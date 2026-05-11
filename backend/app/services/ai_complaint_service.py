"""
NyaayPath — AI Complaint Drafting Service (v2)

Produces a professionally structured, advocate-level consumer complaint
under the Consumer Protection Act, 2019 — suitable for actual filing
before a District/State/National Consumer Disputes Redressal Commission.

Output contract (8 mandatory sections):
  title               — Formal complaint title with section reference
  jurisdiction        — Applicable commission (District/State/National)
  parties             — Complainant and Opposite Party names
  facts_of_case       — Full chronological legal narration (4–6 paragraphs)
  details_of_dispute  — Deficiency linkage and liability analysis
  pre_litigation_efforts — Written notices, communications, failed resolution
  cause_of_action     — Accrual date and CPA sections establishing liability
  jurisdiction_note   — Why this Commission has territorial jurisdiction
  annexures           — Numbered evidence list
  prayer              — Exact relief with amounts (refund, compensation, costs, interest)
  verification        — Standard verification clause
  _model              — Model identifier (internal)

DRAFTING RULES (HARD):
  1. Full rewrite — never echo raw user input verbatim
  2. Third-person formal legal narration throughout
  3. Every fact must establish or support liability
  4. Precise legal vocabulary: deficiency in service, unfair trade practice,
     manufacturing defect, failure to honour warranty, negligence, mental agony
  5. No vague filler: 'inconvenience caused', 'acted in good faith', 'as promised'
  6. No placeholders — omit gracefully if data absent
  7. Evidence mentioned naturally in narration AND listed in Annexures
  8. Prayer must include refund/replacement, compensation, litigation cost, interest
"""

import json
import logging
import re
from typing import Optional

log = logging.getLogger("ai_complaint")


# ---------------------------------------------------------------------------
# Jurisdiction resolver  (Consumer Protection Act, 2019)
# ---------------------------------------------------------------------------
def _resolve_jurisdiction(claim_amount: Optional[float]) -> tuple[str, str]:
    """
    Returns (commission_name, section_reference) based on claim amount.
    CPA 2019 thresholds: S.34 (District ≤ ₹50L), S.47 (State ≤ ₹2Cr), S.58 (National > ₹2Cr).
    """
    if not claim_amount or claim_amount <= 5_000_000:
        return (
            "District Consumer Disputes Redressal Commission",
            "Section 34 of the Consumer Protection Act, 2019"
        )
    elif claim_amount <= 20_000_000:
        return (
            "State Consumer Disputes Redressal Commission",
            "Section 47 of the Consumer Protection Act, 2019"
        )
    else:
        return (
            "National Consumer Disputes Redressal Commission",
            "Section 58 of the Consumer Protection Act, 2019"
        )


# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------
def _build_prompt(case_data: dict) -> str:
    amount = case_data.get("claim_amount")
    amount_str = f"₹{float(amount):,.0f}" if amount else "as applicable"
    commission, section_ref = _resolve_jurisdiction(amount)

    # Build evidence string for natural mention
    evidence_raw = case_data.get("evidence", "").strip()
    if evidence_raw:
        evidence_items = [e.strip() for e in evidence_raw.split(",") if e.strip()]
        evidence_clause = (
            "The Complainant is in possession of the following documentary evidence: "
            + "; ".join(f"({chr(97+i)}) {ev}" for i, ev in enumerate(evidence_items))
            + "."
        )
        annexures_hint = "\n".join(
            f"  - Annexure-{chr(65+i)}: {ev}" for i, ev in enumerate(evidence_items)
        )
    else:
        evidence_clause = ""
        annexures_hint = "  - Annexure-A: Relevant supporting documents"

    relief_raw = case_data.get("relief_sought", "Full Refund").strip() or "Full Refund"
    location = case_data.get("location", "the jurisdiction of this Commission").strip() or "the jurisdiction of this Commission"

    return f"""You are a senior Indian consumer litigation advocate with 15+ years of experience
drafting complaints before Consumer Disputes Redressal Commissions.

Your task is to PROFESSIONALLY REWRITE and CONSTRUCT a legally persuasive complaint — NOT to
summarise the facts provided. Transform every raw detail into formal third-person legal narration.

═══════════════════════════════════════
CASE DATA (source of truth — do not hallucinate beyond this)
═══════════════════════════════════════
Complainant Name  : {case_data.get('complainant_name', 'the Complainant')}
Opposite Party    : {case_data.get('company_name', 'the Opposite Party')}
Claim Amount      : {amount_str}
Date of Incident  : {case_data.get('incident_date', 'the date of transaction')}
Location          : {location}
Problem Facts     : {case_data.get('problem_description', case_data.get('description', ''))}
Evidence Available: {evidence_raw or 'As available'}
Relief Sought     : {relief_raw}
Applicable Forum  : {commission} ({section_ref})

═══════════════════════════════════════
MANDATORY DRAFTING RULES (VIOLATION = INVALID OUTPUT)
═══════════════════════════════════════
RULE 1 — FULL REWRITE: Never echo raw user wording. Recast every fact in formal legal language.
  BAD:  "They stopped replying to my emails."
  GOOD: "Despite repeated written communications and formal follow-ups by the Complainant,
         the Opposite Party maintained a studied silence and failed to provide any
         substantive response or remedial action whatsoever."

RULE 2 — CHRONOLOGY: Facts must flow: purchase/transaction → product/service details →
  defect/problem → resolution attempts → Opposite Party's failure → resulting prejudice.

RULE 3 — LIABILITY LINKAGE: Every factual paragraph must explicitly link conduct to:
  deficiency in service (S.2(11) CPA 2019), unfair trade practice (S.2(47)),
  or defective goods (S.2(10)).

RULE 4 — LEGAL PRECISION: Use exclusively: deficiency in service, unfair trade practice,
  manufacturing defect, failure to honour warranty, negligence, mental agony and harassment,
  financial loss. NEVER use: inconvenience caused, not as promised, acted in good faith.

RULE 5 — NO PLACEHOLDERS: Omit any field gracefully if data is absent. Never write
  "address not available", "[insert]", or blank fields.

RULE 6 — EVIDENCE INTEGRATION: {evidence_clause}
  Mention evidence naturally in the narration AND list it in annexures.

RULE 7 — PRAYER MANDATORY ITEMS: (a) exact refund/replacement of {amount_str},
  (b) compensation for mental agony (10–25% of claim), (c) litigation costs (₹5,000–₹25,000),
  (d) interest at 9% per annum from date of cause of action, (e) any other just relief.

RULE 8 — HUMAN ADVOCATE STYLE: Output must read as if drafted by a junior litigation associate
  and reviewed by a senior partner. Formal, persuasive, coherent, judge-ready.

═══════════════════════════════════════
ANNEXURES GUIDANCE (use these):
═══════════════════════════════════════
{annexures_hint}

═══════════════════════════════════════
MANDATORY OUTPUT FORMAT
Return ONLY valid JSON. No markdown fences. No explanations. No extra keys.
═══════════════════════════════════════

{{
  "title": "Complaint under Section 35 of the Consumer Protection Act, 2019",
  "jurisdiction": "{commission}",
  "parties": {{
    "complainant": "{case_data.get('complainant_name', 'the Complainant')}",
    "opposite_party": "{case_data.get('company_name', 'the Opposite Party')}"
  }},
  "facts_of_case": "<4–6 paragraph formal legal narrative. Paragraph 1: identity of parties and nature of transaction (what was purchased/contracted, when, from where, for how much). Paragraph 2: precise product/service description and the Opposite Party's representations at the time. Paragraph 3: chronological account of the defect, deficiency, or failure — specific dates, specific failures. Paragraph 4: all steps taken by the Complainant to seek redressal — correspondence, visits, calls, formal notice. Paragraph 5: the Opposite Party's response or studied silence. Paragraph 6 (if needed): continuing prejudice, financial exposure, mental agony.>",
  "details_of_dispute": "<2–3 paragraphs analytically establishing: (a) how the Opposite Party's conduct constitutes deficiency in service under S.2(11) CPA 2019, (b) how it constitutes unfair trade practice under S.2(47) where applicable, (c) the specific contractual or statutory obligation breached.>",
  "pre_litigation_efforts": "<1–2 paragraphs describing all pre-filing efforts: legal notices sent (dates/mode), phone/email follow-ups, any partial response from the Opposite Party, outcome of those efforts, and why filing is now necessary.>",
  "cause_of_action": "<1–2 paragraphs: (a) date on which cause of action first arose, (b) whether it is continuing, (c) CPA provisions establishing this Commission's jurisdiction over the subject matter — cite S.34/S.47/S.58 as applicable, S.2(6) consumer definition, S.2(10) defective goods, S.2(11) deficiency, S.2(47) unfair trade practice.>",
  "jurisdiction_note": "<1 concise paragraph: territorial jurisdiction — why this Commission (District/State) in {location} has jurisdiction. Reference Section 34(b) or 47(b) — place where the Opposite Party carries on business OR place where the cause of action arose.>",
  "annexures": [
    "<Annexure-A: document description>",
    "<Annexure-B: document description — include only what exists in evidence data>"
  ],
  "prayer": [
    "Direct the Opposite Party to refund the sum of {amount_str} to the Complainant forthwith, being the full consideration paid for the defective/deficient goods/services;",
    "Award compensation of ₹<10–25% of {amount_str}, calculated and stated precisely> to the Complainant for the mental agony, harassment, and financial loss suffered due to the negligence and deficiency in service of the Opposite Party;",
    "Award litigation costs of ₹<₹5,000–₹25,000 range, proportionate to claim> to the Complainant;",
    "Direct the Opposite Party to pay interest at the rate of 9% per annum on the principal sum of {amount_str} from <date of cause of action> until the date of actual payment;",
    "Pass such other and further order(s) as this Hon'ble Commission may deem fit and proper in the facts and circumstances of the case."
  ],
  "verification": "I, <Complainant Name>, the Complainant above named, do hereby solemnly affirm and verify that the contents of the above complaint are true and correct to the best of my knowledge and belief, that no part of it is false and nothing material has been concealed therefrom. Verified at <Location> on this day of <Month>, <Year>."
}}
"""


# ---------------------------------------------------------------------------
# JSON extractor — strips any accidental markdown wrappers
# ---------------------------------------------------------------------------
def _extract_json(raw: str) -> dict:
    """Strip ```json ... ``` fences if the model wrapped output, then parse."""
    cleaned = re.sub(r"```(?:json)?", "", raw).replace("```", "").strip()
    # Handle edge case: model sometimes wraps in a top-level object key
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try extracting the first {...} block
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise


# ---------------------------------------------------------------------------
# Required keys validator
# ---------------------------------------------------------------------------
_REQUIRED_KEYS = {
    "title", "jurisdiction", "parties",
    "facts_of_case", "details_of_dispute", "pre_litigation_efforts",
    "cause_of_action", "jurisdiction_note", "annexures", "prayer", "verification"
}

_LEGACY_KEY_MAP = {
    # If the model returns the old schema keys, remap gracefully
    "facts": "facts_of_case",
    "grounds": "details_of_dispute",
}


def _normalise_draft(draft: dict) -> dict:
    """
    Remap any legacy keys from the old 6-field schema to the new 11-field schema.
    Ensures backward-compatibility if Groq falls back to older patterns.
    """
    for old_key, new_key in _LEGACY_KEY_MAP.items():
        if old_key in draft and new_key not in draft:
            draft[new_key] = draft.pop(old_key)

    # Ensure annexures is always a list
    if "annexures" in draft and isinstance(draft["annexures"], str):
        draft["annexures"] = [draft["annexures"]]

    # Ensure prayer is always a list
    if "prayer" in draft and isinstance(draft["prayer"], str):
        draft["prayer"] = [draft["prayer"]]

    return draft


# ---------------------------------------------------------------------------
# Public function
# ---------------------------------------------------------------------------
def generate_ai_complaint_draft(case_data: dict) -> dict:
    """
    Use the Gemini/Groq LLM to draft a fully structured, advocate-level
    consumer complaint under the Consumer Protection Act, 2019.

    Args:
        case_data: dict with keys from the Case model + raw_data blob.
                   Expected keys: complainant_name, company_name, claim_amount,
                   incident_date, location, problem_description, evidence, relief_sought.

    Returns:
        dict with keys: title, jurisdiction, parties, facts_of_case,
        details_of_dispute, pre_litigation_efforts, cause_of_action,
        jurisdiction_note, annexures, prayer, verification, _model.

    Raises:
        RuntimeError: If both LLM providers fail or return malformed JSON.

    ARCHITECTURE NOTE: This function ALWAYS generates in English.
    Do NOT pass language instructions to this prompt. Legal documents must
    remain in English for Indian court compatibility and to prevent hallucination.
    """
    from app.utils.llm import generate_response  # avoid circular import at module level

    prompt = _build_prompt(case_data)
    log.info("[AI Complaint v2] Sending structured draft request to LLM...")

    try:
        result = generate_response(prompt)
        raw_text = result.get("text", "")
        model_used = result.get("model", "unknown")
        log.info("[AI Complaint v2] Draft received from model: %s", model_used)

        draft = _extract_json(raw_text)
        draft = _normalise_draft(draft)

        missing = _REQUIRED_KEYS - set(draft.keys())
        if missing:
            log.warning("[AI Complaint v2] LLM response missing keys: %s — attempting graceful fill", missing)
            # Gracefully populate missing keys rather than hard-failing
            for key in missing:
                if key == "annexures":
                    draft[key] = ["Annexure-A: Supporting documents as available"]
                elif key == "prayer":
                    draft[key] = ["Such other relief as this Hon'ble Commission deems fit."]
                elif key == "verification":
                    complainant = case_data.get("complainant_name", "the Complainant")
                    loc = case_data.get("location", "India")
                    draft[key] = (
                        f"I, {complainant}, do hereby solemnly verify that the contents of "
                        f"this complaint are true and correct to the best of my knowledge. "
                        f"Verified at {loc}."
                    )
                else:
                    draft[key] = ""

        draft["_model"] = model_used
        return draft

    except json.JSONDecodeError as e:
        log.error("[AI Complaint v2] Failed to parse LLM JSON: %s", e)
        raise RuntimeError(
            "The AI returned a malformed response. Please try again in a moment."
        )
    except Exception as e:
        log.error("[AI Complaint v2] Draft generation failed: %s", e)
        raise


# ---------------------------------------------------------------------------
# Hindi Case Summary — separate from English document drafting
# ---------------------------------------------------------------------------
def generate_hindi_case_summary(draft: dict, case_data: dict) -> str:
    """
    Generate a plain-Hindi explanatory summary of an English complaint draft.

    This is NOT a translation of the legal document. It is a user-facing
    explanation written in natural Hindi that helps the complainant understand:
      - What the complaint says in simple terms
      - Which legal sections apply and why
      - What the prayer (relief) asks for
      - What to expect next

    ARCHITECTURAL RULE: This function is called ONLY when explicitly requested
    (include_hindi_summary=True). The English draft is always generated first.
    If this function fails, the English draft is returned unaffected.

    Args:
        draft:     The completed English complaint dict (8-section schema).
        case_data: The original case input dict for context.

    Returns:
        A Hindi string (2-4 paragraphs). Falls back to empty string on failure.
    """
    from app.utils.llm import generate_response

    complainant = draft.get("parties", {}).get("complainant", "शिकायतकर्ता")
    opposite = draft.get("parties", {}).get("opposite_party", "विरोधी पक्ष")
    jurisdiction = draft.get("jurisdiction", "जिला उपभोक्ता आयोग")
    amount = case_data.get("claim_amount", "")
    amount_str = f"₹{float(amount):,.0f}" if amount else "संबंधित राशि"

    prayer_items = draft.get("prayer", [])
    prayer_summary = "; ".join(prayer_items[:2]) if prayer_items else "उचित राहत"

    prompt = (
        "LANGUAGE INSTRUCTION: Respond entirely in Hindi (हिंदी). "
        "Use natural, warm, conversational Hindi — not legal jargon. "
        "This explanation is for a common citizen, not a lawyer.\n\n"
        f"एक उपभोक्ता शिकायत तैयार की गई है। नीचे दी गई जानकारी के आधार पर, "
        f"शिकायतकर्ता को हिंदी में एक सरल और स्पष्ट सारांश दें।\n\n"
        f"शिकायतकर्ता: {complainant}\n"
        f"विरोधी पक्ष: {opposite}\n"
        f"दावा राशि: {amount_str}\n"
        f"न्यायालय: {jurisdiction}\n"
        f"माँगी गई राहत: {prayer_summary}\n\n"
        "कृपया 3-4 अनुच्छेद में बताएं:\n"
        "1. यह शिकायत किस बारे में है और क्यों दायर की गई है\n"
        "2. कौन से कानून लागू होते हैं (धारा नंबर अंग्रेजी में रखें जैसे Section 35, CPA 2019)\n"
        "3. आपने क्या राहत माँगी है\n"
        "4. अब आगे क्या होगा — अगले कदम क्या हैं\n\n"
        "अस्वीकरण के रूप में अंत में जोड़ें: "
        "यह कानूनी जानकारी है, कानूनी सलाह नहीं। "
        "अपनी स्थिति के लिए एक योग्य अधिवक्ता से परामर्श करें।"
    )

    try:
        result = generate_response(prompt)
        summary = result.get("text", "").strip()
        if not summary:
            raise ValueError("Empty response from LLM")
        log.info("[Hindi Summary] Generated successfully (%d chars)", len(summary))
        return summary
    except Exception as e:
        log.warning("[Hindi Summary] Generation failed: %s", e)
        return ""

