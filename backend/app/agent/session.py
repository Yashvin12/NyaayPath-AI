"""
NyaayPath — In-Memory Session Manager

Stores conversation sessions in a Python dict.
Each session tracks the agent phase, intake data, conversation
history, and analysis results across multiple HTTP requests.

Note: This resets on server restart. For production, swap with
Redis or a database-backed store.
"""

import uuid
from typing import Optional

from app.agent.state import Phase


# In-memory store: session_id → session dict
_sessions: dict[str, dict] = {}


def create_session() -> dict:
    """Create a new session with default state."""
    session_id = str(uuid.uuid4())
    session = {
        "session_id": session_id,
        "current_phase": Phase.INTAKE,
        "intake_data": {},
        "conversation_history": [],
        "response": "",
        "analysis_result": {},
        "sources": [],
    }
    _sessions[session_id] = session
    return session


def get_session(session_id: str) -> Optional[dict]:
    """Retrieve an existing session by ID."""
    return _sessions.get(session_id)


def save_session(session_id: str, state: dict) -> None:
    """Persist the updated state back to the store."""
    if session_id not in _sessions:
        _sessions[session_id] = {}
    _sessions[session_id].update(state)
    # Ensure session_id is always present
    _sessions[session_id]["session_id"] = session_id


def delete_session(session_id: str) -> None:
    """Remove a session."""
    _sessions.pop(session_id, None)


def list_sessions() -> list[str]:
    """Return all active session IDs (for debugging)."""
    return list(_sessions.keys())
