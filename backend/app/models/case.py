from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.database import Base

class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # INTAKE, ANALYSIS, DOC_GEN, GUIDANCE, CLOSED
    status = Column(String, default="INTAKE") 
    
    # Store dynamic JSON data collected during intake
    # e.g., {"amount": 15000, "state": "Maharashtra", "issue": "defective_product"}
    intake_data = Column(JSON, default=dict)
    
    # Store AI analysis results
    # e.g., {"jurisdiction": "District", "applicable_law": "CPA 2019"}
    analysis_data = Column(JSON, default=dict)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationship to user
    user = relationship("User", backref="cases")
