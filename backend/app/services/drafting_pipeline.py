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

    # ── Step 6: Vocabulary Firewall ───────────────────────────────────────────
    log.info("[Pipeline] Step 6: Running vocabulary firewall for category=%s...", facts.category)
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
