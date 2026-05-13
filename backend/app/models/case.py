from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import enum

class CaseStatus(str, enum.Enum):
    in_progress = "in_progress"
    notice_sent = "notice_sent"
    resolved = "resolved"

class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    description = Column(String, nullable=False)
    incident_date = Column(String, nullable=False)
    claim_amount = Column(Float, nullable=False)
    category = Column(String, index=True)
    location = Column(String, nullable=True)  # State/city for jurisdiction personalization
    status = Column(Enum(CaseStatus), default=CaseStatus.in_progress)
    session_id = Column(String, nullable=True, index=True)  # For anonymous→user handoff

    # ── Intake fields stored permanently (source of truth for doc generation) ──
    complainant_name = Column(String, nullable=True)
    company_name = Column(String, nullable=True)
    evidence = Column(String, nullable=True)           # Comma-separated evidence items
    relief_sought = Column(String, nullable=True)      # e.g. "Full Refund"
    raw_data = Column(JSON, nullable=True)             # Full JSON blob of intake_data

    # ── SINGLE SOURCE OF TRUTH: Finalized AI draft ───────────────────────────
    # Once set by the AI drafting pipeline, this is the canonical document.
    # PDF export MUST read from here — NEVER re-run template logic against this.
    # Treated as a versioned legal artifact: immutable after first set.
    # Use the /api/document/ai-draft?force_regenerate=true flag to overwrite.
    draft_sections = Column(JSON, nullable=True)       # 8-section structured AI draft dict
    draft_finalized_at = Column(DateTime(timezone=True), nullable=True)  # timestamp of last generation

    # Foreign key to User (nullable for freemium anonymous cases)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    owner = relationship("User", back_populates="cases")
    step_progress = relationship("CaseStepProgress", back_populates="case", cascade="all, delete-orphan")
