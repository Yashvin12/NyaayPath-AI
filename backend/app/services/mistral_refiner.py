"""
NyaayPath — Mistral Refiner (2-Call Architecture)

Takes Groq-generated sections and refines them to advocate-grade quality
using exactly 2 Mistral Medium calls:

  Call 1 — Refine Narrative batch (facts, deficiency, pre-litigation, cause of action)
  Call 2 — Refine Legal batch    (jurisdiction, prayer, verification)
            (annexures are not refined — they are evidence labels, not prose)

Refinement philosophy:
  - PRESERVE: all facts, dates, amounts, party names, legal citations
  - IMPROVE: tone, phrasing, flow, legal vocabulary, persuasive structure
  - TARGET: mid-level Indian litigation associate style, reviewed by senior partner
  - FORBIDDEN: adding new facts, changing amounts, inventing notices/evidence

Graceful degradation:
  If Mistral is unavailable (no API key) or times out, Groq-generated
  sections are returned unchanged. The pipeline never blocks on Mistral.
"""

import json
import re
import logging

from app.services.fact_locker import LockedFacts
from app.utils.llm import generate_with_mistral

log = logging.getLogger("mistral_refiner")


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
# Call 1 — Refine Narrative Sections
# ---------------------------------------------------------------------------
def _build_narrative_refine_prompt(sections: dict, facts: LockedFacts) -> str:
    return f"""You are a senior Indian litigation advocate reviewing a junior associate's draft.
Your task is to REFINE the following four sections of a legal complaint.

You MUST:
  - Preserve ALL facts, dates, amounts, and party names EXACTLY as written
  - Preserve all statutory section references
  - Improve: legal vocabulary, sentence flow, paragraph coherence, persuasive structure
  - Ensure every paragraph maintains advocate-level formality
  - Eliminate robotic phrasing, vague filler, and emotional excess

You MUST NOT:
  - Add new dates, parties, amounts, or facts not present in the input
  - Invent legal notices, conversations, or evidence
  - Change the legal theory or forum
  - Reduce section length significantly (refinement, not summarization)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOCKED FACTS (for reference only — do not contradict):
{facts.to_prompt_block()}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CATEGORY: {facts.category}
APPLICABLE LAW: {facts.applicable_law}
LEGAL FORUM: {facts.legal_forum}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTIONS TO REFINE:

facts_of_case:
{sections.get('facts_of_case', '')}

details_of_dispute:
{sections.get('details_of_dispute', '')}

pre_litigation_efforts:
{sections.get('pre_litigation_efforts', '')}

cause_of_action:
{sections.get('cause_of_action', '')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Return ONLY valid JSON. No markdown fences. No explanations.

{{
  "facts_of_case": "<refined version — same factual content, improved language>",
  "details_of_dispute": "<refined version>",
  "pre_litigation_efforts": "<refined version>",
  "cause_of_action": "<refined version>"
}}"""


# ---------------------------------------------------------------------------
# Call 2 — Refine Legal/Structural Sections
# ---------------------------------------------------------------------------
def _build_legal_refine_prompt(sections: dict, facts: LockedFacts) -> str:
    prayer_text = "\n".join(
        f"  {i+1}. {item}"
        for i, item in enumerate(sections.get("prayer", []))
    )

    return f"""You are a senior Indian litigation advocate refining the structural legal sections
of a formal complaint. Apply the same standards as an experienced practitioner reviewing
a junior associate's work.

You MUST:
  - Preserve party names, amounts, and legal citations EXACTLY
  - Sharpen the jurisdiction argument with precise statutory references
  - Ensure prayer items are legally precise and quantified where possible
  - Verify the verification clause is in standard Indian court format

You MUST NOT:
  - Add new legal grounds, evidence, or facts
  - Change the forum or applicable law
  - Reduce the prayer items or remove any relief sought

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOCKED FACTS:
{facts.to_prompt_block()}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SECTIONS TO REFINE:

jurisdiction_note:
{sections.get('jurisdiction_note', '')}

prayer (list):
{prayer_text}

verification:
{sections.get('verification', '')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Return ONLY valid JSON. No markdown fences. No explanations.

{{
  "jurisdiction_note": "<refined jurisdiction section>",
  "prayer": [
    "<refined prayer item 1>",
    "<refined prayer item 2>",
    "<refined prayer item 3>",
    "<refined prayer item 4>",
    "<refined prayer item 5>"
  ],
  "verification": "<refined standard Indian court verification clause>"
}}"""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def refine_sections(sections: dict, facts: LockedFacts) -> dict:
    """
    Refine Groq-generated sections using 2 Mistral Medium calls.

    Call 1 — Narrative refinement: facts, deficiency, pre-litigation, cause of action
    Call 2 — Legal refinement: jurisdiction, prayer, verification
              (annexures are not refined — they are evidence labels, not prose)

    If Mistral is unavailable or fails, the original Groq sections are returned
    unchanged. This function never raises — it degrades gracefully.

    Args:
        sections: Dict of 8 sections from section_generator.generate_sections()
        facts: LockedFacts object (immutable constraints for the refiner)

    Returns:
        Dict of 8 sections (refined where Mistral succeeded, original otherwise)
    """
    refined = dict(sections)  # Start with Groq output as baseline

    # ── Mistral Call 1: Narrative refinement ─────────────────────────────────
    try:
        prompt1 = _build_narrative_refine_prompt(sections, facts)
        result1 = generate_with_mistral(prompt1)
        raw1 = _extract_json(result1["text"])

        for key in ["facts_of_case", "details_of_dispute", "pre_litigation_efforts", "cause_of_action"]:
            val = raw1.get(key, "")
            if val and isinstance(val, str) and val.strip():
                refined[key] = val.strip()

        log.info("[Refiner] Narrative batch refined via %s", result1["model"])

    except Exception as e:
        log.warning(
            "[Refiner] Narrative Mistral refinement failed: %s — using Groq output as-is", e
        )

    # ── Mistral Call 2: Legal/structural refinement ──────────────────────────
    try:
        prompt2 = _build_legal_refine_prompt(sections, facts)
        result2 = generate_with_mistral(prompt2)
        raw2 = _extract_json(result2["text"])

        # Jurisdiction note
        jn = raw2.get("jurisdiction_note", "")
        if jn and isinstance(jn, str) and jn.strip():
            refined["jurisdiction_note"] = jn.strip()

        # Prayer — must remain a list
        pr = raw2.get("prayer", [])
        if isinstance(pr, list) and len(pr) >= 3:
            refined["prayer"] = [str(p).strip() for p in pr if str(p).strip()]

        # Verification
        ver = raw2.get("verification", "")
        if ver and isinstance(ver, str) and ver.strip():
            refined["verification"] = ver.strip()

        log.info("[Refiner] Legal batch refined via %s", result2["model"])

    except Exception as e:
        log.warning(
            "[Refiner] Legal Mistral refinement failed: %s — using Groq output as-is", e
        )

    # Annexures are never refined — they are immutable evidence labels
    # (already set by section_generator from LockedFacts)

    log.info("[Refiner] Section refinement complete for category=%s", facts.category)
    return refined
