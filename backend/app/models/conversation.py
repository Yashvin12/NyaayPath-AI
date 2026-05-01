from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.database import Base

class Conversation(Base):
    """
    Stores the chat history between the User and the AI Agent.
    """
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"))
    
    # The actual message text
    content = Column(String, nullable=False)
    
    # "user" or "assistant"
    role = Column(String, nullable=False)
    
    # Store any metadata (e.g., tokens used, retrieved documents)
    metadata_json = Column(JSON, default=dict)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship to case
    case = relationship("Case", backref="conversations")
