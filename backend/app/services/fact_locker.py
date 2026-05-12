"""
NyaayPath — Fact Locker

Extracts and freezes case facts into an immutable LockedFacts object
BEFORE any AI generation occurs. AI refinement calls receive this object
as read-only context — they cannot mutate dates, amounts, names, or evidence.

This prevents:
  - Hallucinated dates, parties, or amounts
  - Fact drift across multiple LLM calls
  - Cross-contamination between AI-generated sections

Usage:
    from app.services.fact_locker import lock_facts
    facts = lock_facts(case_data)   # frozen — cannot be modified
"""

import re
import logging
from dataclasses import dataclass, field
from typing import Optional

log = logging.getLogger("fact_locker")


# ---------------------------------------------------------------------------
# LockedFacts — immutable source of truth for all AI generation
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class LockedFacts:
    """
    Immutable snapshot of case facts extracted from the Case DB record.
    All AI generation calls receive this object. None of its fields can
    be mutated once created — enforced by Python's frozen dataclass.
    """
    complainant_name: str
    opposite_party: str
    claim_amount: Optional[float]
    claim_amount_str: str          # pre-formatted: "₹45,000/-"
    incident_date: str
    location: str
    description: str               # cleaned, formal factual description
    relief_sought: str
    evidence: tuple                # immutable tuple (not list)
    category: str                  # e.g. "CONSUMER_DISPUTE"
    applicable_law: str            # from CASE_TYPES registry
    legal_forum: str               # e.g. "District Consumer Disputes Redressal Commission"
    jurisdiction_section: str      # e.g. "Section 34 of the Consumer Protection Act, 2019"

    def to_prompt_block(self) -> str:
        """
        Returns a formatted fact block for injection into LLM prompts.
        This is the ONLY way AI gets access to case facts.
        """
        evidence_str = "; ".join(self.evidence) if self.evidence else "As available"
        return (
            f"LOCKED CASE FACTS (do not alter, invent, or contradict):\n"
            f"  Complainant     : {self.complainant_name}\n"
            f"  Opposite Party  : {self.opposite_party}\n"
            f"  Claim Amount    : {self.claim_amount_str}\n"
            f"  Date of Incident: {self.incident_date}\n"
            f"  Location        : {self.location}\n"
            f"  Category        : {self.category}\n"
            f"  Legal Forum     : {self.legal_forum}\n"
            f"  Applicable Law  : {self.applicable_law}\n"
            f"  Relief Sought   : {self.relief_sought}\n"
            f"  Evidence        : {evidence_str}\n"
            f"  Facts           : {self.description}\n"
        )


# ---------------------------------------------------------------------------
# Amount formatter
# ---------------------------------------------------------------------------
def _format_claim_amount(amount) -> tuple[Optional[float], str]:
    """
    Parse and format claim amount from various input types.
    Returns (float_value, formatted_string).
    """
    if not amount:
        return None, "the amount in dispute"

    try:
        # Strip currency symbols and commas
        cleaned = re.sub(r"[^\d.]", "", str(amount))
        val = float(cleaned) if cleaned else None
        if val is None:
            return None, "the amount in dispute"

        # Indian comma formatting
        val_int = int(val)
        s = str(val_int)
        if len(s) <= 3:
            formatted = s
        else:
            last3 = s[-3:]
            rest = s[:-3]
            groups = []
            while len(rest) > 2:
                groups.append(rest[-2:])
                rest = rest[:-2]
            if rest:
                groups.append(rest)
            formatted = ",".join(reversed(groups)) + "," + last3
        return val, f"₹{formatted}/-"
    except (ValueError, TypeError):
        return None, "the amount in dispute"


# ---------------------------------------------------------------------------
# Jurisdiction resolver
# ---------------------------------------------------------------------------
def _resolve_jurisdiction(claim_amount: Optional[float], category: str) -> tuple[str, str, str]:
    """
    Returns (legal_forum, applicable_law, jurisdiction_section) based on
    category and claim amount.
    """
    from app.services.legal_intake_classifier import CASE_TYPES

    meta = CASE_TYPES.get(category.upper(), CASE_TYPES["OTHER"])
    forum = meta["forum"]
    law = meta["applicable_law"]

    # Consumer disputes: further refine forum by claim amount (CPA 2019 thresholds)
    if "CONSUMER" in category.upper() or category.upper() in (
        "EDUCATION_DISPUTE", "INSURANCE_DISPUTE", "MEDICAL_NEGLIGENCE",
        "BANKING_FINANCIAL", "CONTRACT_TORT",
    ):
        if not claim_amount or claim_amount <= 5_000_000:
            forum = "District Consumer Disputes Redressal Commission"
            section = "Section 34 of the Consumer Protection Act, 2019"
        elif claim_amount <= 20_000_000:
            forum = "State Consumer Disputes Redressal Commission"
            section = "Section 47 of the Consumer Protection Act, 2019"
        else:
            forum = "National Consumer Disputes Redressal Commission"
            section = "Section 58 of the Consumer Protection Act, 2019"
        law = "Consumer Protection Act, 2019"
    elif "TENANCY" in category.upper():
        section = "State Rent Control Act / Transfer of Property Act, 1882"
    elif "EMPLOYMENT" in category.upper():
        section = "Industrial Disputes Act, 1947 / Payment of Wages Act, 1936"
    elif "CRIMINAL" in category.upper() or "CYBERCRIME" in category.upper():
        section = "Indian Penal Code, 1860 / Information Technology Act, 2000"
    elif "PROPERTY" in category.upper():
        section = "RERA, 2016 / Transfer of Property Act, 1882"
    else:
        section = "Code of Civil Procedure, 1908"

    return forum, law, section


# ---------------------------------------------------------------------------
# Evidence parser
# ---------------------------------------------------------------------------
def _parse_evidence(evidence_raw) -> tuple:
    """
    Parse evidence from string or list into a clean immutable tuple.
    Filters out 'None of these' and empty entries.
    """
    if not evidence_raw:
        return ()
    if isinstance(evidence_raw, (list, tuple)):
        items = list(evidence_raw)
    else:
        items = re.split(r"[,\n;]", str(evidence_raw))
    cleaned = [
        e.strip() for e in items
        if e.strip() and e.strip().lower() not in ("none of these", "none", "")
    ]
    return tuple(cleaned)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def lock_facts(case_data: dict) -> LockedFacts:
    """
    Extract and freeze case facts from a case data dict.

    The dict may come from:
      - A Case ORM object converted to dict
      - The raw_data JSON blob
      - A merged dict of both (as done in documents.py)

    Args:
        case_data: dict with fields from the Case model and/or raw_data blob.

    Returns:
        LockedFacts — frozen dataclass. Cannot be modified after creation.
    """
    # ── Complainant & Opposite Party ───────────────────────────────────────
    complainant = (
        case_data.get("complainant_name") or
        case_data.get("complainant") or
        "[Complainant Name]"
    ).strip()

    opposite = (
        case_data.get("company_name") or
        case_data.get("opposite_party") or
        case_data.get("company") or
        "[Opposite Party]"
    ).strip()

    # ── Amount ──────────────────────────────────────────────────────────────
    raw_amount = (
        case_data.get("claim_amount") or
        case_data.get("amount") or
        case_data.get("amount_involved")
    )
    claim_float, claim_str = _format_claim_amount(raw_amount)

    # ── Date ────────────────────────────────────────────────────────────────
    date = (
        case_data.get("incident_date") or
        case_data.get("date_of_incident") or
        case_data.get("incident_date") or
        "the relevant date"
    ).strip()

    # ── Location ────────────────────────────────────────────────────────────
    location = (
        case_data.get("location") or
        case_data.get("state") or
        case_data.get("state_location") or
        "the jurisdiction of this Commission"
    ).strip()

    # ── Description ─────────────────────────────────────────────────────────
    description = (
        case_data.get("description") or
        case_data.get("problem_description") or
        case_data.get("incident_summary") or
        "The details of the dispute shall be elaborated at the time of hearing."
    ).strip()

    # ── Relief ──────────────────────────────────────────────────────────────
    relief = (
        case_data.get("relief_sought") or
        case_data.get("desired_resolution") or
        "appropriate relief"
    ).strip()

    # ── Evidence ────────────────────────────────────────────────────────────
    evidence = _parse_evidence(
        case_data.get("evidence") or
        case_data.get("available_documents") or
        ""
    )

    # ── Category & Jurisdiction ─────────────────────────────────────────────
    category = (
        case_data.get("category") or
        case_data.get("case_type") or
        "CONSUMER_DISPUTE"
    ).upper().strip()

    forum, law, section = _resolve_jurisdiction(claim_float, category)

    facts = LockedFacts(
        complainant_name=complainant,
        opposite_party=opposite,
        claim_amount=claim_float,
        claim_amount_str=claim_str,
        incident_date=date,
        location=location,
        description=description,
        relief_sought=relief,
        evidence=evidence,
        category=category,
        applicable_law=law,
        legal_forum=forum,
        jurisdiction_section=section,
    )

    log.info(
        "[FactLocker] Facts locked for category=%s complainant=%s amount=%s",
        category, complainant, claim_str
    )
    return facts
