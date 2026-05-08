"""
NyaayPath — Agent State Definitions

Defines the state schema for the LangGraph agent, intake field
configuration, and phase enum used across the agent module.
"""

from typing import TypedDict, Annotated, Optional
from enum import Enum
import operator


# ---------------------------------------------------------------------------
# Phase Enum — the 4 states of our legal agent
# ---------------------------------------------------------------------------
class Phase(str, Enum):
    INTAKE = "INTAKE"
    ANALYSIS = "ANALYSIS"
    DOCUMENT_GEN = "DOCUMENT_GEN"
    GUIDANCE = "GUIDANCE"


# ---------------------------------------------------------------------------
# Intake Field Definitions — what we need to collect from the user
# ---------------------------------------------------------------------------
INTAKE_FIELDS = {
    "problem_description": {
        "question": "Please tell me what happened in your own words. Describe the issue you are facing.",
        "type": "free_text",
        "required": True,
    },
    "product_category": {
        "question": "What type of product or service is this about? (e.g., Electronics, Banking, E-commerce, Telecom)",
        "type": "text",
        "required": True,
    },
    "company_name": {
        "question": "What is the name of the company or seller involved?",
        "type": "text",
        "required": True,
    },
    "amount": {
        "question": "How much money is involved? (approximate amount in ₹)",
        "type": "number",
        "required": True,
    },
    "date_of_incident": {
        "question": "When did this incident happen? (approximate date, e.g., 'January 2025' or '15 March 2025')",
        "type": "date",
        "required": True,
    },
    "state_location": {
        "question": "Which state or city are you located in?",
        "type": "text",
        "required": True,
    },
    "relief_sought": {
        "question": "What outcome would you like? (Full refund / Replacement / Compensation / Other)",
        "type": "choice",
        "required": True,
    },
    "evidence": {
        "question": "What proof do you have? (Bill/Invoice, Photos, Emails/Chat screenshots, Warranty card, or None)",
        "type": "checklist",
        "required": True,
    },
}


# ---------------------------------------------------------------------------
# LangGraph Agent State — passed between all nodes
# ---------------------------------------------------------------------------
class AgentState(TypedDict):
    """The state object that flows through the LangGraph agent."""
    user_message: str                                       # Current user message
    current_phase: str                                      # INTAKE / ANALYSIS / etc.
    intake_data: dict                                       # Collected intake fields
    conversation_history: Annotated[list, operator.add]     # Appended each turn
    response: str                                           # AI response for this turn
    analysis_result: dict                                   # Filled after ANALYSIS
    sources: list                                           # RAG source citations
    confidence: float                                       # Extraction/Response confidence
    next_step: str                                          # Logical next step for user
    model_used: str                                         # Gemini or Groq
    language: str                                           # "en" | "hi" — user's preferred language


def get_missing_fields(intake_data: dict) -> list[str]:
    """Return list of required field names not yet collected."""
    missing = []
    for field_name, config in INTAKE_FIELDS.items():
        if config["required"] and not intake_data.get(field_name):
            missing.append(field_name)
    return missing


def get_collected_fields(intake_data: dict) -> list[str]:
    """Return list of field names that have been collected."""
    return [f for f in INTAKE_FIELDS if intake_data.get(f)]


def intake_progress(intake_data: dict) -> dict:
    """Return a progress summary of the intake phase."""
    collected = get_collected_fields(intake_data)
    missing = get_missing_fields(intake_data)
    total = len(INTAKE_FIELDS)
    return {
        "collected": collected,
        "missing": missing,
        "total_fields": total,
        "percent_complete": round(len(collected) / total * 100),
    }
