"""
NyaayPath — Procedure Tracking Service Layer

Pure business logic for step tracking. No I/O beyond what is passed in.

Functions:
  - get_steps_with_status:    merges GPS steps with DB tracking records
  - update_step_status:       upserts a single step's status in the DB
  - calculate_progress:       computes aggregate progress metrics
  - validate_step_number:     checks if a step number is valid for a case
  - build_case_assessment:    determines legal viability (no LLM)
  - build_summary:            generates a case-specific headline + subtext
  - build_notes:              produces human-readable contextual notes
  - build_progress_message:   returns user guidance based on current progress
"""

from datetime import datetime, date, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.models.case_step_progress import CaseStepProgress
from app.services.procedure_service import build_procedure_plan, _resolve_jurisdiction

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
LIMITATION_DAYS = 730       # CPA 2019 S.69: 2-year filing window
NEAR_LIMIT_DAYS = 600       # Days after which a "near limit" warning applies


# ---------------------------------------------------------------------------
# Internal helper: load the raw GPS steps for a case
# ---------------------------------------------------------------------------
def _get_raw_steps(case: Any) -> list[dict]:
    """Build the ordered GPS steps from the existing procedure service."""
    plan = build_procedure_plan(case)
    return plan["steps"]


# ---------------------------------------------------------------------------
# Internal helper: load existing tracking records indexed by step_number
# ---------------------------------------------------------------------------
def _load_tracking_index(db: Session, case_id: int) -> dict[int, CaseStepProgress]:
    """Return a dict of {step_number: CaseStepProgress} for quick lookup."""
    rows = db.query(CaseStepProgress).filter(CaseStepProgress.case_id == case_id).all()
    return {row.step_number: row for row in rows}


# ---------------------------------------------------------------------------
# Internal helper: parse incident date string into a date object
# ---------------------------------------------------------------------------
def _parse_date(date_str: str) -> date | None:
    """Try multiple date formats. Returns a date object or None."""
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%B %Y", "%b %Y", "%d %B %Y", "%d %b %Y"):
        try:
            return datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------------------
# Public: get_steps_with_status
# ---------------------------------------------------------------------------
def get_steps_with_status(case: Any, db: Session) -> list[dict]:
    """
    Merge GPS-generated steps with persisted tracking data.

    For every step:
      - If a CaseStepProgress row exists → use its status and updated_at.
      - If no row exists → default to status="pending", updated_at=None.
    """
    raw_steps = _get_raw_steps(case)
    tracking_index = _load_tracking_index(db, case.id)

    merged = []
    for step in raw_steps:
        num = step["step_number"]
        record = tracking_index.get(num)
        merged.append({
            **step,
            "status": record.status if record else "pending",
            "updated_at": record.updated_at if record else None,
        })
    return merged


# ---------------------------------------------------------------------------
# Public: update_step_status
# ---------------------------------------------------------------------------
def update_step_status(
    case: Any,
    step_number: int,
    new_status: str,
    db: Session,
) -> list[dict]:
    """
    Upsert the status of a single step, then return the full merged step list.

    Uses a get-or-create pattern compatible with both SQLite (dev) and
    PostgreSQL (production) without relying on dialect-specific upsert syntax.
    """
    record = (
        db.query(CaseStepProgress)
        .filter(
            CaseStepProgress.case_id == case.id,
            CaseStepProgress.step_number == step_number,
        )
        .first()
    )

    if record:
        record.status = new_status
        record.updated_at = datetime.utcnow()
    else:
        record = CaseStepProgress(
            case_id=case.id,
            step_number=step_number,
            status=new_status,
        )
        db.add(record)

    db.commit()
    db.refresh(record)

    return get_steps_with_status(case, db)


# ---------------------------------------------------------------------------
# Public: calculate_progress
# ---------------------------------------------------------------------------
def calculate_progress(steps: list[dict]) -> dict:
    """
    Derive aggregate progress from the merged step list.

    Returns:
        {"total_steps": int, "completed_steps": int, "percentage": int}
    """
    total = len(steps)
    completed = sum(1 for s in steps if s.get("status") == "completed")
    percentage = round((completed / total) * 100) if total > 0 else 0
    return {
        "total_steps": total,
        "completed_steps": completed,
        "percentage": percentage,
    }


# ---------------------------------------------------------------------------
# Public: validate_step_number
# ---------------------------------------------------------------------------
def validate_step_number(step_number: int, case: Any) -> bool:
    """Return True if step_number is within the valid range for this case."""
    raw_steps = _get_raw_steps(case)
    valid_numbers = {s["step_number"] for s in raw_steps}
    return step_number in valid_numbers


# ===========================================================================
# INTELLIGENCE LAYER (v2) — deterministic, no LLM
# ===========================================================================

# ---------------------------------------------------------------------------
# Public: build_case_assessment
# ---------------------------------------------------------------------------
def build_case_assessment(case: Any) -> dict:
    """
    Compute the legal viability of a case from its raw data.

    Rules (CPA 2019 S.69):
      - days > 730 → expired       → consult_lawyer
      - days > 600 → near_limit    → urgent_action
      - else       → within_time   → proceed

    Maintainability:
      - valid   if claim_amount > 0
      - invalid if claim_amount is zero or missing
    """
    today = datetime.now().date()
    parsed = _parse_date(case.incident_date)
    days_since = (today - parsed).days if parsed else 0

    if days_since > LIMITATION_DAYS:
        limitation_status = "expired"
        recommended_action = "consult_lawyer"
    elif days_since > NEAR_LIMIT_DAYS:
        limitation_status = "near_limit"
        recommended_action = "urgent_action"
    else:
        limitation_status = "within_time"
        recommended_action = "proceed"

    maintainability = "valid" if (case.claim_amount or 0) > 0 else "invalid"

    return {
        "maintainability": maintainability,
        "limitation_status": limitation_status,
        "recommended_action": recommended_action,
    }


# ---------------------------------------------------------------------------
# Public: build_summary
# ---------------------------------------------------------------------------
def build_summary(case: Any, assessment: dict) -> dict:
    """
    Generate a case-specific human-readable headline and subtext.
    Every string is derived from real case data — no generic text.
    """
    jurisdiction = _resolve_jurisdiction(case.claim_amount)
    court = jurisdiction["court"]
    location = getattr(case, "location", None) or "your district"

    # Headline depends on the recommended action
    action = assessment["recommended_action"]
    if action == "proceed":
        headline = "Your case is valid and ready to proceed"
    elif action == "urgent_action":
        headline = "Your case is valid — but act fast before the deadline"
    else:
        headline = "Your case needs legal review before filing"

    subtext = (
        f"You fall under {court} jurisdiction in {location} "
        f"with a claim of ₹{case.claim_amount:,.0f}. "
        + (
            "You are well within the 2-year limitation period."
            if assessment["limitation_status"] == "within_time"
            else "The filing deadline is approaching — do not delay."
            if assessment["limitation_status"] == "near_limit"
            else "The 2-year limitation period may have expired. Consult a lawyer immediately."
        )
    )

    return {"headline": headline, "subtext": subtext}


# ---------------------------------------------------------------------------
# Public: build_notes
# ---------------------------------------------------------------------------
def build_notes(case: Any, assessment: dict) -> list[str]:
    """
    Produce a list of case-specific contextual notes.
    Each note is a plain-English sentence derived from real case fields.
    """
    jurisdiction = _resolve_jurisdiction(case.claim_amount)
    notes = []

    # Jurisdiction insight
    notes.append(
        f"Your claim amount of ₹{case.claim_amount:,.0f} places your case under "
        f"{jurisdiction['court']} jurisdiction (S.{34 if jurisdiction['level'] == 'district' else 35 if jurisdiction['level'] == 'state' else 36} CPA 2019)."
    )

    # Limitation insight
    parsed = _parse_date(case.incident_date)
    if parsed:
        days_since = (datetime.now().date() - parsed).days
        days_remaining = max(LIMITATION_DAYS - days_since, 0)
        if assessment["limitation_status"] == "within_time":
            notes.append(f"You are within the 2-year limitation period — {days_remaining} days remaining to file.")
        elif assessment["limitation_status"] == "near_limit":
            notes.append(f"⚠️ Only {days_remaining} days remaining before the limitation deadline (S.69 CPA 2019). File immediately.")
        else:
            notes.append("⚠️ The 2-year limitation period appears to have expired. A condonation application may be required.")

    # Court fee insight
    notes.append(f"The applicable court fee for your claim is {jurisdiction['court_fee']}.")

    # Recommendation note
    action = assessment["recommended_action"]
    if action == "proceed":
        notes.append("Your case appears maintainable. You may proceed with the filing process.")
    elif action == "urgent_action":
        notes.append("Begin filing immediately to avoid missing the legal deadline.")
    else:
        notes.append("Consult a qualified lawyer before proceeding — your case has a high limitation risk.")

    return notes


# ---------------------------------------------------------------------------
# Public: build_progress_message
# ---------------------------------------------------------------------------
def build_progress_message(progress: dict) -> str:
    """
    Return a user-facing guidance string based on current step completion.

    Args:
        progress: dict with keys total_steps, completed_steps, percentage.
    """
    completed = progress.get("completed_steps", 0)
    total = progress.get("total_steps", 0)

    if completed == 0:
        return "You are at the beginning. Start with Step 1: Review your complaint document."
    elif completed < total:
        next_step = completed + 1
        return f"You are making progress ({completed} of {total} steps done). Continue to Step {next_step}."
    else:
        return "All steps completed. Your case has been filed. Await the commission's notification for your first hearing date."



# ---------------------------------------------------------------------------
# Internal helper: load the raw GPS steps for a case
# ---------------------------------------------------------------------------
def _get_raw_steps(case: Any) -> list[dict]:
    """Build the ordered GPS steps from the existing procedure service."""
    plan = build_procedure_plan(case)
    return plan["steps"]


# ---------------------------------------------------------------------------
# Internal helper: load existing tracking records indexed by step_number
# ---------------------------------------------------------------------------
def _load_tracking_index(db: Session, case_id: int) -> dict[int, CaseStepProgress]:
    """Return a dict of {step_number: CaseStepProgress} for quick lookup."""
    rows = db.query(CaseStepProgress).filter(CaseStepProgress.case_id == case_id).all()
    return {row.step_number: row for row in rows}


# ---------------------------------------------------------------------------
# Public: get_steps_with_status
# ---------------------------------------------------------------------------
def get_steps_with_status(case: Any, db: Session) -> list[dict]:
    """
    Merge GPS-generated steps with persisted tracking data.

    For every step:
      - If a CaseStepProgress row exists → use its status and updated_at.
      - If no row exists → default to status="pending", updated_at=None.
    """
    raw_steps = _get_raw_steps(case)
    tracking_index = _load_tracking_index(db, case.id)

    merged = []
    for step in raw_steps:
        num = step["step_number"]
        record = tracking_index.get(num)
        merged.append({
            **step,
            "status": record.status if record else "pending",
            "updated_at": record.updated_at if record else None,
        })
    return merged


# ---------------------------------------------------------------------------
# Public: update_step_status
# ---------------------------------------------------------------------------
def update_step_status(
    case: Any,
    step_number: int,
    new_status: str,
    db: Session,
) -> list[dict]:
    """
    Upsert the status of a single step, then return the full merged step list.

    Uses a get-or-create pattern compatible with both SQLite (dev) and
    PostgreSQL (production) without relying on dialect-specific upsert syntax.

    Args:
        case:        The Case ORM object.
        step_number: Which step to update (validated upstream).
        new_status:  "pending" or "completed" (validated upstream).
        db:          Active SQLAlchemy session.
    """
    record = (
        db.query(CaseStepProgress)
        .filter(
            CaseStepProgress.case_id == case.id,
            CaseStepProgress.step_number == step_number,
        )
        .first()
    )

    if record:
        record.status = new_status
        record.updated_at = datetime.utcnow()
    else:
        record = CaseStepProgress(
            case_id=case.id,
            step_number=step_number,
            status=new_status,
        )
        db.add(record)

    db.commit()
    db.refresh(record)

    return get_steps_with_status(case, db)


# ---------------------------------------------------------------------------
# Public: calculate_progress
# ---------------------------------------------------------------------------
def calculate_progress(steps: list[dict]) -> dict:
    """
    Derive aggregate progress from the merged step list.

    Returns:
        {"total_steps": int, "completed_steps": int, "percentage": int}
    """
    total = len(steps)
    completed = sum(1 for s in steps if s.get("status") == "completed")
    percentage = round((completed / total) * 100) if total > 0 else 0
    return {
        "total_steps": total,
        "completed_steps": completed,
        "percentage": percentage,
    }


# ---------------------------------------------------------------------------
# Public: validate_step_number
# ---------------------------------------------------------------------------
def validate_step_number(step_number: int, case: Any) -> bool:
    """Return True if step_number is within the valid range for this case."""
    raw_steps = _get_raw_steps(case)
    valid_numbers = {s["step_number"] for s in raw_steps}
    return step_number in valid_numbers
