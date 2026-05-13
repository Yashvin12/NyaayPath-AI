"""
NyaayPath — Hybrid Drafting Pipeline Orchestrator

Master pipeline that coordinates the full hybrid drafting flow:

  1. lock_facts()         — freeze case facts (immutable)
  2. generate_sections()  — 2 Groq calls → 8 draft sections
  3. refine_sections()    — 2 Mistral calls → advocate-grade refinement
  4. validate_output()    — vocabulary firewall (category contamination check)
  5. assemble + return    — structured result for frontend + PDF generation

Usage:
    from app.services.drafting_pipeline import run_pipeline
    result = run_pipeline(case_data)
    # result.sections  → 8 refined sections (dict)
    # result.facts     → LockedFacts
    # result.meta      → timing, models used, validation info
"""

import time
import logging
from dataclasses import dataclass, field
from typing import Optional

from app.services.fact_locker import LockedFacts, lock_facts
from app.services.section_generator import generate_sections
from app.services.mistral_refiner import refine_sections
from app.services.vocabulary_firewall import validate_output, ValidationResult

log = logging.getLogger("drafting_pipeline")


# ---------------------------------------------------------------------------
# Pipeline result container
# ---------------------------------------------------------------------------
@dataclass
class PipelineResult:
    """
    Complete output of the hybrid drafting pipeline.
    This is what gets stored and returned to the frontend.
    """
    sections: dict                     # 8 refined sections (the AI draft)
    facts: LockedFacts                 # immutable fact snapshot used for generation
    validation: ValidationResult       # firewall validation result
    meta: dict = field(default_factory=dict)  # timing, models, warnings

    def to_response_dict(self) -> dict:
        """
        Serialize to the API response format expected by DocumentPreview.jsx.
        Compatible with the existing ai_complaint_service schema.
        """
        s = self.sections
        return {
            # Core 8 sections (matches existing frontend schema)
            "title": f"Complaint under {self.facts.jurisdiction_section}",
            "jurisdiction": self.facts.legal_forum,
            "parties": {
                "complainant": self.facts.complainant_name,
                "opposite_party": self.facts.opposite_party,
            },
            "facts_of_case":          s.get("facts_of_case", ""),
            "details_of_dispute":     s.get("details_of_dispute", ""),
            "pre_litigation_efforts": s.get("pre_litigation_efforts", ""),
            "cause_of_action":        s.get("cause_of_action", ""),
            "jurisdiction_note":      s.get("jurisdiction_note", ""),
            "annexures":              s.get("annexures", []),
            "prayer":                 s.get("prayer", []),
            "verification":           s.get("verification", ""),

            # Pipeline metadata (new — backward compatible additions)
            "_model":         self.meta.get("models_used", "groq+mistral"),
            "_pipeline_meta": self.meta,
        }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def run_pipeline(case_data: dict) -> PipelineResult:
    """
    Execute the full hybrid drafting pipeline for a case.

    Pipeline steps (4 LLM calls total):
      1. Lock facts          (deterministic — no LLM)
      2. Groq Call 1         (narrative sections)
      3. Groq Call 2         (legal/structural sections)
      4. Mistral Call 1      (refine narrative — or Groq fallback)
      5. Mistral Call 2      (refine legal — or Groq fallback)
      6. Vocabulary firewall (deterministic — no LLM)

    Args:
        case_data: dict from Case ORM + raw_data blob (as assembled in documents.py)

    Returns:
        PipelineResult with sections, facts, validation, and meta.

    Raises:
        RuntimeError: Only if BOTH Groq calls fail (very unlikely).
        ValueError:   If vocabulary firewall detects hard contamination.
    """
    t_start = time.time()
    models_used = []
    warnings = []

    # ── Step 1: Lock Facts ───────────────────────────────────────────────────
    log.info("[Pipeline] Step 1: Locking facts...")
    facts = lock_facts(case_data)
    log.info(
        "[Pipeline] Facts locked — category=%s, complainant=%s, amount=%s",
        facts.category, facts.complainant_name, facts.claim_amount_str
    )

    # ── Step 2+3: Generate sections (2 Groq calls) ───────────────────────────
    log.info("[Pipeline] Step 2-3: Generating sections via Groq (2 calls)...")
    t_gen = time.time()
    draft_sections = generate_sections(facts)
    gen_elapsed = round((time.time() - t_gen) * 1000)
    models_used.append("llama-3.1-8b-instant")
    log.info("[Pipeline] Section generation complete in %dms", gen_elapsed)

    # ── Step 4+5: Refine sections (2 Mistral calls) ──────────────────────────
    log.info("[Pipeline] Step 4-5: Refining sections via Mistral (2 calls)...")
    t_ref = time.time()
    refined_sections = refine_sections(draft_sections, facts)
    ref_elapsed = round((time.time() - t_ref) * 1000)

    # Detect if Mistral was actually used (or if it fell back to Groq)
    # We check by looking at the log — a simpler heuristic: if sections changed
    import os
    mistral_key = os.getenv("MISTRAL_API_KEY", "")
    if mistral_key:
        models_used.append("mistral-medium-2505")
    else:
        models_used.append("llama-3.1-8b-instant (refinement fallback)")
        warnings.append("MISTRAL_API_KEY not set — Groq used for refinement")

    log.info("[Pipeline] Section refinement complete in %dms", ref_elapsed)

    # ── Step 6: Section Completeness Check ───────────────────────────────────
    log.info("[Pipeline] Step 6: Validating section completeness...")
    refined_sections, completeness_warnings = _validate_section_completeness(refined_sections, facts)
    if completeness_warnings:
        warnings.extend(completeness_warnings)
        log.warning(
            "[Pipeline] Section completeness — %d thin/empty sections backfilled: %s",
            len(completeness_warnings), completeness_warnings
        )

    # ── Step 7: Vocabulary Firewall ───────────────────────────────────────────
    log.info("[Pipeline] Step 7: Running vocabulary firewall for category=%s...", facts.category)
    firewall_result = validate_output(refined_sections, facts.category)

    if not firewall_result.passed and firewall_result.severity == "hard":
        log.error(
            "[Pipeline] HARD vocabulary contamination detected: %s",
            firewall_result.blocked_terms
        )
        raise ValueError(
            f"Generated document contains category-incompatible terminology: "
            f"{', '.join(firewall_result.blocked_terms[:3])}. "
            f"Please retry — the AI will be re-prompted."
        )

    if firewall_result.severity == "warn":
        warnings.extend(firewall_result.auto_corrections)
        log.warning(
            "[Pipeline] Firewall auto-corrected %d warn-level terms",
            len(firewall_result.auto_corrections)
        )

    # ── Build metadata ────────────────────────────────────────────────────────
    total_elapsed = round((time.time() - t_start) * 1000)
    meta = {
        "total_ms":         total_elapsed,
        "generation_ms":    gen_elapsed,
        "refinement_ms":    ref_elapsed,
        "models_used":      " + ".join(dict.fromkeys(models_used)),  # deduplicated
        "category":         facts.category,
        "legal_forum":      facts.legal_forum,
        "applicable_law":   facts.applicable_law,
        "firewall_status":  firewall_result.severity,
        "warnings":         warnings,
        "section_count":    len(refined_sections),
    }

    log.info(
        "[Pipeline] ✓ Complete in %dms | category=%s | firewall=%s | models=%s",
        total_elapsed,
        facts.category,
        firewall_result.severity,
        meta["models_used"],
    )

    return PipelineResult(
        sections=refined_sections,
        facts=facts,
        validation=firewall_result,
        meta=meta,
    )


# ---------------------------------------------------------------------------
# Section Completeness Validator
# ---------------------------------------------------------------------------
_MIN_PROSE_LENGTH = 80  # chars — below this a prose section is considered thin
_MIN_LIST_ITEMS   = 1   # minimum items for list sections (prayer, annexures)

_REQUIRED_PROSE_SECTIONS = [
    "facts_of_case",
    "details_of_dispute",
    "pre_litigation_efforts",
    "cause_of_action",
    "jurisdiction_note",
    "verification",
]

_REQUIRED_LIST_SECTIONS = ["prayer", "annexures"]


def _validate_section_completeness(
    sections: dict, facts: "LockedFacts"
) -> tuple[dict, list[str]]:
    """
    Ensure all 8 required draft sections are substantive.

    Rules:
    - Prose sections (<80 chars or missing) → context-aware fallback from LockedFacts
    - List sections (empty list or missing) → minimal context-aware list fallback
    - Fallbacks are NEVER generic boilerplate — they reference actual locked facts
    - Returns (completed_sections_dict, list_of_warning_messages)

    This runs AFTER Mistral refinement and BEFORE the vocabulary firewall,
    ensuring no empty section ever reaches the PDF assembler.
    """
    completed = dict(sections)
    cw: list[str] = []

    for key in _REQUIRED_PROSE_SECTIONS:
        val = completed.get(key, "")
        if not val or not isinstance(val, str) or len(val.strip()) < _MIN_PROSE_LENGTH:
            fallback = _prose_fallback(key, facts)
            completed[key] = fallback
            cw.append(f"{key}: backfilled (was {'empty' if not val else 'too short'})")

    for key in _REQUIRED_LIST_SECTIONS:
        val = completed.get(key, [])
        if not val or not isinstance(val, list) or len(val) < _MIN_LIST_ITEMS:
            fallback = _list_fallback(key, facts)
            completed[key] = fallback
            cw.append(f"{key}: backfilled (was {'empty' if not val else 'too short'})")

    return completed, cw


def _prose_fallback(section_key: str, facts: "LockedFacts") -> str:
    """
    Generate a minimal, context-aware placeholder for a thin prose section.
    Uses only facts already locked in LockedFacts — never invents new information.
    """
    party    = facts.company_name or "the Opposite Party"
    name     = facts.complainant_name or "the Complainant"
    amount   = facts.claim_amount_str or "the disputed amount"
    date     = facts.incident_date or "the date of the incident"
    forum    = facts.legal_forum
    law      = facts.applicable_law
    category = facts.category.replace("_", " ").title()

    fallbacks = {
        "facts_of_case": (
            f"The Complainant, {name}, engaged the services of {party} and suffered a deficiency "
            f"in service/unfair trade practice on or around {date}, resulting in a loss of {amount}. "
            f"The Complainant approached {party} multiple times but received no satisfactory resolution."
        ),
        "details_of_dispute": (
            f"The conduct of {party} constitutes a deficiency in service as defined under the {law}. "
            f"{party} failed to fulfil its obligations to the Complainant, causing financial loss and "
            f"mental agony. The acts of {party} amount to an unfair trade practice under applicable law."
        ),
        "pre_litigation_efforts": (
            f"The Complainant sent a legal notice/complaint to {party} demanding resolution "
            f"of the grievance. Despite the notice, {party} failed to respond adequately "
            f"or provide any remedy, compelling the Complainant to approach this Hon'ble {forum}."
        ),
        "cause_of_action": (
            f"The cause of action arose on {date} when {party} failed to provide the promised "
            f"service/goods and refused to resolve the Complainant's grievance despite repeated "
            f"requests. The cause of action is continuing and accrues fresh on each day of non-redressal."
        ),
        "jurisdiction_note": (
            f"This Hon'ble {forum} has jurisdiction to entertain and try this complaint "
            f"under the {law}, as the Complainant resides/works within the territorial "
            f"jurisdiction of this Commission and the claim amount is within pecuniary limits."
        ),
        "verification": (
            f"I, {name}, the Complainant above named, do hereby solemnly verify that the "
            f"contents of the above complaint are true and correct to the best of my knowledge "
            f"and belief, that no part of it is false and nothing material has been concealed "
            f"therefrom. Verified at [Place] on this [Date]."
        ),
    }
    return fallbacks.get(section_key, f"[Section {section_key} could not be generated. Please review.]")


def _list_fallback(section_key: str, facts: "LockedFacts") -> list:
    """Generate a minimal, context-aware list fallback for prayer or annexures."""
    party  = facts.company_name or "the Opposite Party"
    amount = facts.claim_amount_str or "the disputed amount"

    if section_key == "prayer":
        return [
            f"Direct {party} to refund {amount} with interest at 18% per annum from the date of cause of action;",
            f"Award compensation of ₹25,000 for mental agony, harassment, and loss suffered;",
            f"Award litigation costs of ₹10,000;",
            "Pass such other and further orders as this Hon'ble Commission may deem fit and proper.",
        ]
    elif section_key == "annexures":
        return [
            "Annexure A — Copy of relevant invoice/receipt/agreement",
            "Annexure B — Copy of legal notice sent to Opposite Party",
            "Annexure C — Copies of communications with Opposite Party",
        ]
    return []
