"""
NyaayPath — Vocabulary Firewall

Category-specific allowed/blocked terminology validation.
Runs after AI generation, before template injection, to prevent
cross-category language contamination.

Architecture:
  - Each category has a set of CONTAMINATION INDICATORS
  - These are words that are domain-specific to OTHER categories
  - If found in a section meant for THIS category → flagged
  - Severity: "hard" (abort), "warn" (auto-correct + log)

Usage:
    from app.services.vocabulary_firewall import validate_output
    result = validate_output(sections_dict, category)
    if not result.passed and result.severity == "hard":
        raise HTTPException(422, detail=result.report())
"""

import re
import logging
from dataclasses import dataclass, field
from typing import Optional

log = logging.getLogger("vocab_firewall")


# ---------------------------------------------------------------------------
# Contamination rules per category
# ---------------------------------------------------------------------------
# Each entry: list of (pattern, severity, replacement_hint)
# severity: "hard" = abort generation | "warn" = auto-correct + log
_CATEGORY_BLOCK: dict[str, list[tuple]] = {

    "CONSUMER_DISPUTE": [
        # Tenancy/property terms should not appear in consumer complaints
        (r"\blandlord\b", "warn", "Opposite Party"),
        (r"\btenant\b", "warn", None),
        (r"\beviction\b", "warn", None),
        (r"\bsecurity deposit\b", "warn", "disputed amount"),
        (r"\brent control\b", "warn", None),
        (r"\brent tribunal\b", "warn", None),
        (r"\bRERA\b", "warn", None),
        (r"\ballotment letter\b", "warn", None),
        (r"\bpossession certificate\b", "warn", None),
        # Criminal/FIR terms should not appear in consumer complaints
        (r"\bFIR\b", "warn", "complaint"),
        (r"\bIPC Section 420\b", "warn", None),
        (r"\bmagistrate\b", "warn", "Hon'ble Commission"),
    ],

    # ── EDUCATION_DISPUTE ────────────────────────────────────────────────────
    # Educational service disputes: deficiency in educational services,
    # unfair trade practice, misleading representations, refund dispute.
    # BLOCK: all product/goods/tenancy/property/criminal domain vocabulary.
    "EDUCATION_DISPUTE": [
        # Product/goods terms — hard block (education is a SERVICE, not a product)
        (r"\bmanufacturing defect\b", "hard", None),
        (r"\bdefective goods\b", "hard", None),
        (r"\bproduct liability\b", "hard", None),
        (r"\bdefective product\b", "hard", None),
        (r"\bwarranty card\b", "hard", None),
        (r"\bservice center\b", "hard", None),
        # Property / tenancy terms
        (r"\beviction\b", "hard", None),
        (r"\btenancy\b", "hard", None),
        (r"\blandlord\b", "hard", None),
        (r"\bRERA\b", "hard", None),
        (r"\ballotment letter\b", "hard", None),
        (r"\bpossession certificate\b", "hard", None),
        (r"\bsecurity deposit\b", "warn", "disputed fee amount"),
        # Transport / airline terms
        (r"\bairline\b", "hard", None),
        (r"\bflight cancellation\b", "hard", None),
        (r"\bticket refund\b", "hard", None),
        # Criminal terms
        (r"\bIPC Section 420\b", "warn", None),
        (r"\bFIR\b", "warn", "complaint"),
    ],

    "TENANCY_RENTAL": [
        # Consumer electronics / product terms
        (r"\bmanufacturing defect\b", "hard", None),
        (r"\bwarranty card\b", "warn", None),
        (r"\bservice center\b", "warn", None),
        (r"\bDefect.*?Section 2\(10\)\b", "hard", None),
        (r"\bconsumer electronics\b", "hard", None),
        (r"\bflipcart\b", "warn", "Opposite Party"),
        (r"\bamazon\b", "warn", "Opposite Party"),
        # Criminal terms
        (r"\bIPC Section 420\b", "warn", None),
        (r"\bcyber crime\b", "warn", None),
    ],

    "PROPERTY_DISPUTE": [
        # Consumer electronics terms
        (r"\bmanufacturing defect\b", "hard", None),
        (r"\bwarranty\b", "warn", None),
        (r"\bservice center\b", "warn", None),
        (r"\bcompressor\b", "warn", None),
        (r"\bPCB\b", "warn", None),
        # Tenancy-specific (builder dispute is different)
        (r"\brent control\b", "warn", None),
        (r"\beverdict of rent tribunal\b", "warn", None),
    ],

    "EMPLOYMENT_LABOUR": [
        # Consumer / product terms
        (r"\bmanufacturing defect\b", "hard", None),
        (r"\bwarranty\b", "warn", None),
        (r"\bconsumer commission\b", "warn", "Labour Court"),
        (r"\bRera\b", "warn", None),
        # Tenancy terms
        (r"\bsecurity deposit\b", "warn", "unpaid dues"),
        (r"\blandlord\b", "hard", None),
        (r"\btenant\b", "hard", None),
    ],

    "CRIMINAL_SCAM_FRAUD": [
        # Consumer commission terms (wrong forum)
        (r"\bDistrict Consumer Disputes\b", "warn", "Magistrate Court"),
        (r"\bConsumer Protection Act\b", "warn", None),
        (r"\bSection 35 of\b", "warn", None),
        # Property / tenancy terms (unrelated)
        (r"\bRERA\b", "warn", None),
        (r"\ballotment\b", "warn", None),
        (r"\bsecurity deposit\b", "warn", None),
    ],

    "CYBERCRIME": [
        # Consumer commission terms (cybercrime goes to cyber cell, not consumer commission)
        (r"\bDistrict Consumer Disputes\b", "warn", "Cyber Crime Cell"),
        (r"\bConsumer Protection Act\b", "warn", None),
        (r"\bSection 35\b", "warn", None),
        # Property terms
        (r"\bRERA\b", "warn", None),
        (r"\ballotment\b", "warn", None),
        # Employment terms
        (r"\bPF account\b", "warn", None),
        (r"\bgratuity\b", "warn", None),
    ],

    "BANKING_FINANCIAL": [
        # Product warranty terms
        (r"\bmanufacturing defect\b", "hard", None),
        (r"\bwarranty\b", "warn", "contractual obligation"),
        (r"\bservice center\b", "warn", None),
        # Tenancy / property
        (r"\blandlord\b", "hard", None),
        (r"\beviction\b", "hard", None),
        (r"\bRERA\b", "warn", None),
        # Education terms
        (r"\btution fee\b", "warn", "disputed amount"),
        (r"\badmission fee\b", "warn", "disputed amount"),
    ],

    "INSURANCE_DISPUTE": [
        # Property / tenancy
        (r"\blandlord\b", "hard", None),
        (r"\beviction\b", "hard", None),
        (r"\brent tribunal\b", "hard", None),
        # Criminal
        (r"\bIPC Section 420\b", "warn", None),
        # Product
        (r"\bmanufacturing defect\b", "hard", None),
    ],

    "MEDICAL_NEGLIGENCE": [
        # Consumer electronics
        (r"\bmanufacturing defect\b", "hard", None),
        (r"\bwarranty\b", "warn", None),
        # Tenancy
        (r"\blandlord\b", "hard", None),
        (r"\beviction\b", "hard", None),
        (r"\bsecurity deposit\b", "hard", None),
    ],

    # ── CONTRACT_TORT ────────────────────────────────────────────────────────
    "CONTRACT_TORT": [
        # Consumer commission terms (contract disputes go to Civil Court)
        (r"\bDistrict Consumer Disputes\b", "warn", "Civil Court"),
        (r"\bConsumer Protection Act\b", "warn", None),
        (r"\bSection 35 of the Consumer Protection\b", "warn", None),
        # Criminal / penal terms
        (r"\bIPC Section 420\b", "warn", None),
        (r"\bFIR\b", "warn", "civil suit"),
        # RERA / property
        (r"\bRERA\b", "warn", None),
    ],

    # ── FAMILY_SUCCESSION ────────────────────────────────────────────────────
    "FAMILY_SUCCESSION": [
        (r"\bmanufacturing defect\b", "hard", None),
        (r"\bConsumer Protection Act\b", "hard", None),
        (r"\bDistrict Consumer Disputes\b", "hard", None),
        (r"\bRERA\b", "warn", None),
    ],

    # ── GOVERNMENT_PUBLIC_RIGHTS ─────────────────────────────────────────────
    "GOVERNMENT_PUBLIC_RIGHTS": [
        (r"\bmanufacturing defect\b", "hard", None),
        (r"\bConsumer Protection Act\b", "warn", None),
    ],
}


# Default: no special blocks for OTHER / CONTRACT_TORT / FAMILY_SUCCESSION / etc.
_DEFAULT_BLOCK: list[tuple] = []


# ---------------------------------------------------------------------------
# ValidationResult
# ---------------------------------------------------------------------------
@dataclass
class ValidationResult:
    passed: bool
    severity: str               # "ok", "warn", "hard"
    blocked_terms: list[str] = field(default_factory=list)
    auto_corrections: list[str] = field(default_factory=list)
    corrected_text: Optional[str] = None

    def report(self) -> str:
        if self.passed:
            return f"[FirewallOK] {len(self.auto_corrections)} auto-corrections applied."
        return (
            f"[FirewallFAIL] Severity={self.severity}. "
            f"Blocked terms: {', '.join(self.blocked_terms)}"
        )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def validate_section(text: str, category: str) -> ValidationResult:
    """
    Validate a single section of text against the category's vocabulary rules.

    Args:
        text: The generated/refined section text.
        category: The locked case category key (e.g. "CONSUMER_DISPUTE").

    Returns:
        ValidationResult indicating pass/warn/hard-fail.
    """
    rules = _CATEGORY_BLOCK.get(category.upper(), _DEFAULT_BLOCK)
    if not rules:
        return ValidationResult(passed=True, severity="ok")

    blocked_hard = []
    blocked_warn = []
    corrections = []
    working_text = text

    for pattern, severity, replacement in rules:
        matches = re.findall(pattern, working_text, flags=re.IGNORECASE)
        if not matches:
            continue

        if severity == "hard":
            blocked_hard.extend(matches)
        else:
            blocked_warn.extend(matches)
            if replacement:
                corrected = re.sub(pattern, replacement, working_text, flags=re.IGNORECASE)
                corrections.append(f"'{matches[0]}' → '{replacement}'")
                working_text = corrected

    if blocked_hard:
        return ValidationResult(
            passed=False,
            severity="hard",
            blocked_terms=blocked_hard + blocked_warn,
            auto_corrections=corrections,
        )

    if blocked_warn:
        log.warning(
            "[Firewall] Category=%s — %d warn-level contaminations auto-corrected: %s",
            category, len(blocked_warn), corrections
        )
        return ValidationResult(
            passed=True,
            severity="warn",
            blocked_terms=blocked_warn,
            auto_corrections=corrections,
            corrected_text=working_text if corrections else None,
        )

    return ValidationResult(passed=True, severity="ok")


def validate_output(sections: dict, category: str) -> ValidationResult:
    """
    Validate all generated sections together against category vocabulary rules.

    Args:
        sections: dict of section_name → section_text (or list for prayer/annexures)
        category: The locked case category.

    Returns:
        Aggregated ValidationResult.
    """
    all_blocked_hard = []
    all_blocked_warn = []
    all_corrections = []
    corrected_sections = {}

    for name, content in sections.items():
        if isinstance(content, list):
            text = " ".join(str(c) for c in content)
        else:
            text = str(content or "")

        result = validate_section(text, category)

        if not result.passed:
            all_blocked_hard.extend(result.blocked_terms)
        elif result.severity == "warn":
            all_blocked_warn.extend(result.blocked_terms)
            all_corrections.extend(result.auto_corrections)
            # Apply corrections to the section
            if result.corrected_text and not isinstance(content, list):
                corrected_sections[name] = result.corrected_text

    if all_blocked_hard:
        return ValidationResult(
            passed=False,
            severity="hard",
            blocked_terms=all_blocked_hard,
            auto_corrections=all_corrections,
        )

    if all_blocked_warn:
        return ValidationResult(
            passed=True,
            severity="warn",
            blocked_terms=all_blocked_warn,
            auto_corrections=all_corrections,
        )

    return ValidationResult(passed=True, severity="ok")
