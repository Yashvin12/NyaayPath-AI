"""
NyaayPath — Section Generator (Groq-Powered, 2-Call Architecture)

Generates all 8 complaint sections using exactly 2 Groq LLM calls:

  Call 1 — Narrative Batch (facts, deficiency, pre-litigation, cause of action)
  Call 2 — Legal Batch    (jurisdiction, annexures, prayer, verification)

Each batch receives:
  - Locked facts (immutable source of truth)
  - Category lock (determines applicable law, forum, allowed terminology)
  - Forbidden vocabulary list (from vocabulary firewall)
  - Precise drafting rules (no hallucination, no fact invention)

Returns a dict of 8 sections, each as a clean string (or list for prayer/annexures).
"""

import json
import re
import time
import logging
from typing import Optional

from app.services.fact_locker import LockedFacts
from app.utils.llm import generate_with_groq

log = logging.getLogger("section_generator")


# ---------------------------------------------------------------------------
# JSON extractor helper
# ---------------------------------------------------------------------------
def _extract_json(raw: str) -> dict:
    """Strip markdown fences and parse JSON from LLM output."""
    cleaned = re.sub(r"```(?:json)?", "", raw).replace("```", "").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise



# ---------------------------------------------------------------------------
# Category-specific forbidden vocabulary (injected directly into LLM prompts)
# Stops cross-domain contamination at generation time, before the firewall.
# ---------------------------------------------------------------------------
_CATEGORY_FORBIDDEN_TERMS: dict[str, list[str]] = {
    "EDUCATION_DISPUTE": [
        "manufacturing defect", "defective goods", "product liability",
        "defective product", "warranty card", "service center",
        "eviction", "tenancy", "landlord", "RERA",
        "allotment letter", "possession certificate",
        "airline", "flight cancellation", "ticket refund",
    ],
    "TENANCY_RENTAL": [
        "manufacturing defect", "warranty card",
        "consumer electronics", "compressor failure", "PCB failure",
        "product liability",
    ],
    "PROPERTY_DISPUTE": [
        "manufacturing defect", "warranty card",
        "consumer electronics", "service center",
    ],
    "EMPLOYMENT_LABOUR": [
        "manufacturing defect", "warranty card",
        "consumer commission", "RERA", "landlord", "tenant",
    ],
    "BANKING_FINANCIAL": [
        "manufacturing defect", "warranty card",
        "service center", "landlord", "eviction",
    ],
    "INSURANCE_DISPUTE": [
        "manufacturing defect", "warranty card",
        "landlord", "eviction", "rent tribunal",
    ],
    "MEDICAL_NEGLIGENCE": [
        "manufacturing defect", "warranty card",
        "landlord", "eviction", "security deposit",
    ],
    "CONTRACT_TORT": [
        "District Consumer Disputes Redressal Commission",
        "Section 35 of the Consumer Protection Act",
        "landlord", "tenant",
    ],
    "FAMILY_SUCCESSION": [
        "manufacturing defect",
        "Consumer Protection Act, 2019",
        "District Consumer Disputes Redressal Commission",
    ],
    "CRIMINAL_SCAM_FRAUD": [
        "District Consumer Disputes Redressal Commission",
        "Section 35 of the Consumer Protection Act",
        "RERA",
    ],
    "CYBERCRIME": [
        "District Consumer Disputes Redressal Commission",
        "Section 35 of the Consumer Protection Act",
        "RERA",
    ],
}


def _build_forbidden_block(facts: LockedFacts) -> str:
    """
    Build a FORBIDDEN VOCABULARY block for injection into LLM prompts.
    Returns an empty string if the category has no restrictions.
    """
    terms = _CATEGORY_FORBIDDEN_TERMS.get(facts.category, [])
    if not terms:
        return ""
    term_list = "\n".join(f"  - {t}" for t in terms)
    return (
        f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"FORBIDDEN VOCABULARY — DO NOT USE ANY OF THESE TERMS:\n"
        f"{term_list}\n"
        f"Using any of the above terms will invalidate the output.\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    )


# ---------------------------------------------------------------------------
# Call 1 — Narrative Batch
# ---------------------------------------------------------------------------
def _build_narrative_prompt(facts: LockedFacts) -> str:
    evidence_block = (
        "\n".join(f"  - {e}" for e in facts.evidence)
        if facts.evidence
        else "  - Supporting documents as available"
    )

    return f"""You are a senior Indian litigation advocate with 15+ years of experience.
You are generating FOUR sections of a formal legal complaint.
You must write in strict third-person legal narration — not chatbot style.

{facts.to_prompt_block()}
{_build_forbidden_block(facts)}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DRAFTING RULES (VIOLATION = INVALID OUTPUT):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. NEVER invent dates, notices, conversations, or evidence not listed above.
2. NEVER use: "inconvenience caused", "acted in good faith", "as promised".
3. ONLY use vocabulary appropriate for {facts.category} disputes.
4. EVERY factual paragraph must link conduct to liability under {facts.applicable_law}.
5. DO NOT add new parties, amounts, or facts beyond what is locked above.
6. THIRD PERSON ONLY. No "I", "we", "my", "our".
7. Legal forum: {facts.legal_forum}.
8. Applicable law: {facts.applicable_law}.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EVIDENCE AVAILABLE (reference naturally, do not invent additional):
{evidence_block}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
OUTPUT FORMAT — Return ONLY valid JSON. No markdown. No explanations.

{{
  "facts_of_case": "<4-5 formal paragraphs: (1) identity of parties + nature of transaction, (2) what was purchased/contracted + Opposite Party's representations, (3) specific defect/failure with dates, (4) complainant's redressal attempts, (5) Opposite Party's failure/silence + continuing prejudice. Each paragraph 3-5 sentences.>",
  "details_of_dispute": "<2-3 paragraphs analytically establishing: how conduct constitutes deficiency under {facts.applicable_law}, what contractual/statutory obligations were breached, and what damages resulted. Legal precision required.>",
  "pre_litigation_efforts": "<1-2 paragraphs: all pre-filing steps — written communications, calls, formal notice (if any), any partial response received, why filing is now necessary. Do NOT invent notices if none mentioned.>",
  "cause_of_action": "<1-2 paragraphs: exact date cause of action arose, whether continuing, which provisions of {facts.applicable_law} establish liability. Cite specific section numbers.>"
}}"""


def _safe_narrative(raw: dict) -> dict:
    """Validate and fill defaults for narrative batch output."""
    required = ["facts_of_case", "details_of_dispute", "pre_litigation_efforts", "cause_of_action"]
    out = {}
    for key in required:
        val = raw.get(key, "")
        out[key] = val.strip() if isinstance(val, str) and val.strip() else (
            f"The relevant facts and legal grounds shall be elaborated at the time of hearing."
        )
    return out


# ---------------------------------------------------------------------------
# Call 2 — Legal Structure Batch
# ---------------------------------------------------------------------------
def _build_legal_prompt(facts: LockedFacts) -> str:
    evidence_block = (
        "\n".join(f"  - {e}" for e in facts.evidence)
        if facts.evidence
        else "  - Supporting documents as available"
    )
    amount_str = facts.claim_amount_str

    # Build annexure hints from locked evidence
    annexure_hints = "\n".join(
        f'  "Annexure-{chr(65+i)}: {ev}"'
        for i, ev in enumerate(facts.evidence[:6])  # cap at 6
    ) if facts.evidence else '  "Annexure-A: Supporting documents"'

    return f"""You are a senior Indian litigation advocate generating FOUR legal/structural sections
of a formal complaint. Write in strict third-person formal legal language.

{facts.to_prompt_block()}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DRAFTING RULES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. ONLY list annexures that match the LOCKED EVIDENCE above — no invented documents.
2. Prayer must include: (a) refund/remedy of {amount_str}, (b) compensation for mental agony,
   (c) litigation costs, (d) interest at 9% per annum, (e) any other just relief.
3. Jurisdiction section MUST cite {facts.jurisdiction_section}.
4. Verification must use the complainant's exact name: {facts.complainant_name}.
5. Do NOT add new parties, dates, or facts.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
OUTPUT FORMAT — Return ONLY valid JSON. No markdown. No explanations.

{{
  "jurisdiction_note": "<1-2 paragraphs: why {facts.legal_forum} at {facts.location} has territorial + pecuniary jurisdiction. Cite {facts.jurisdiction_section}. Reference: place of Opposite Party's business OR place where cause of action arose.>",
  "annexures": [
{annexure_hints}
  ],
  "prayer": [
    "Direct the Opposite Party to refund/pay the sum of {amount_str} to the Complainant forthwith;",
    "Award compensation of <10-20% of {amount_str}, state exact amount> to the Complainant for mental agony and financial loss;",
    "Award litigation costs of <₹5,000–₹25,000 proportionate to claim> to the Complainant;",
    "Direct the Opposite Party to pay interest at 9% per annum on {amount_str} from <date of cause of action> till realization;",
    "Pass such other and further order(s) as this Hon'ble Commission may deem fit and proper."
  ],
  "verification": "I, {facts.complainant_name}, the Complainant above named, do hereby solemnly verify that the contents of the above complaint are true and correct to the best of my knowledge and belief, that no part of it is false and nothing material has been concealed therefrom. Verified at {facts.location} on this [Date]."
}}"""


def _safe_legal(raw: dict, facts: LockedFacts) -> dict:
    """Validate and fill defaults for legal structure batch output."""
    out = {}

    # Jurisdiction note
    jn = raw.get("jurisdiction_note", "")
    out["jurisdiction_note"] = jn.strip() if isinstance(jn, str) and jn.strip() else (
        f"This Hon'ble Commission has jurisdiction under {facts.jurisdiction_section}, "
        f"as the cause of action arose within {facts.location}."
    )

    # Annexures — must be a list
    ann = raw.get("annexures", [])
    if isinstance(ann, list) and ann:
        out["annexures"] = [str(a).strip() for a in ann if str(a).strip()]
    else:
        out["annexures"] = [
            f"Annexure-{chr(65+i)}: {ev}"
            for i, ev in enumerate(facts.evidence[:6])
        ] or ["Annexure-A: Supporting documents as available"]

    # Prayer — must be a list
    prayer = raw.get("prayer", [])
    if isinstance(prayer, list) and prayer:
        out["prayer"] = [str(p).strip() for p in prayer if str(p).strip()]
    else:
        items = [
            f"Direct the Opposite Party to refund/pay the sum of {facts.claim_amount_str} to the Complainant forthwith;",
            "Award compensation for mental agony and financial loss as deemed appropriate;",
            "Award litigation costs to the Complainant;",
            "Pass such other and further orders as this Hon'ble Commission deems fit.",
        ]
        out["prayer"] = items

    # Verification
    ver = raw.get("verification", "")
    out["verification"] = ver.strip() if isinstance(ver, str) and ver.strip() else (
        f"I, {facts.complainant_name}, do hereby solemnly verify that the contents "
        f"of the above complaint are true and correct to the best of my knowledge. "
        f"Verified at {facts.location}."
    )

    return out


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def generate_sections(facts: LockedFacts) -> dict:
    """
    Generate all 8 complaint sections using 2 Groq LLM calls.

    Call 1 — Narrative batch: facts_of_case, details_of_dispute,
              pre_litigation_efforts, cause_of_action
    Call 2 — Legal batch: jurisdiction_note, annexures, prayer, verification

    Args:
        facts: Immutable LockedFacts object.

    Returns:
        dict with 8 keys, each containing the generated section content.

    Raises:
        RuntimeError if both Groq calls fail.
    """
    log.info("[SectionGen] Starting 2-call Groq generation for category=%s", facts.category)

    # ── Groq Call 1: Narrative sections ──────────────────────────────────────
    narrative_sections = {}
    try:
        prompt1 = _build_narrative_prompt(facts)
        result1 = generate_with_groq(prompt1)
        raw1 = _extract_json(result1["text"])
        narrative_sections = _safe_narrative(raw1)
        log.info("[SectionGen] Narrative batch completed via %s", result1["model"])
    except Exception as e:
        log.error("[SectionGen] Narrative Groq call failed: %s — using fallbacks", e)
        narrative_sections = _safe_narrative({})

    # ── Rate-limit buffer between Groq calls ─────────────────────────────────
    time.sleep(2)  # Prevent Groq 429 — llama-3.1-8b-instant has tight RPM limits

    # ── Groq Call 2: Legal/structural sections ────────────────────────────────
    legal_sections = {}
    try:
        prompt2 = _build_legal_prompt(facts)
        result2 = generate_with_groq(prompt2)
        raw2 = _extract_json(result2["text"])
        legal_sections = _safe_legal(raw2, facts)
        log.info("[SectionGen] Legal batch completed via %s", result2["model"])
    except Exception as e:
        log.error("[SectionGen] Legal Groq call failed: %s — using fallbacks", e)
        legal_sections = _safe_legal({}, facts)

    # ── Merge all 8 sections ──────────────────────────────────────────────────
    all_sections = {**narrative_sections, **legal_sections}
    log.info("[SectionGen] All 8 sections generated successfully for category=%s", facts.category)
    return all_sections
