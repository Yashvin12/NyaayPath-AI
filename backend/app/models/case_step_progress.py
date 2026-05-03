"""
NyaayPath — CaseStepProgress SQLAlchemy Model

Persists individual step completion status for a legal case.
Each row represents the state of one step for one case.
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class CaseStepProgress(Base):
    __tablename__ = "case_step_progress"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    step_number = Column(Integer, nullable=False)
    status = Column(String, nullable=False, default="pending")  # "pending" | "completed"
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Enforce one row per (case, step) — no duplicates
    __table_args__ = (
        UniqueConstraint("case_id", "step_number", name="uq_case_step"),
    )

    case = relationship("Case", back_populates="step_progress")
