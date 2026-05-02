from sqlalchemy import Column, Integer, String, Float, DateTime, Enum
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
    status = Column(Enum(CaseStatus), default=CaseStatus.in_progress)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
