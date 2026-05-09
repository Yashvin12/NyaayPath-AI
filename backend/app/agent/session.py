"""
NyaayPath — Session Manager (Redis-backed with in-memory fallback)

Stores conversation sessions using Redis when available, with a transparent
fallback to the original in-memory dict for local development.

Each session tracks:
  - current_phase (INTAKE / ANALYSIS / GUIDANCE)
  - intake_data (collected form fields)
  - conversation_history (message log)
  - analysis_result (post-analysis structured data)
  - sources (RAG citations)
  - conversation_id (stable UUID per conversation)

TTL: Sessions expire after REDIS_SESSION_TTL seconds (default: 1 hour).
On server restart, in-memory sessions are lost but Redis sessions persist.
"""

import uuid
import logging
from typing import Optional

from app.agent.state import Phase
from app.utils.redis_client import get_session_data, set_session_data, delete_session_data

log = logging.getLogger("session")

# ---------------------------------------------------------------------------
# Fallback in-memory store (used when Redis is unavailable)
# ---------------------------------------------------------------------------
_sessions: dict[str, dict] = {}


def _default_session(session_id: str) -> dict:
    """Return the canonical default session structure."""
    return {
        "session_id": session_id,
        "current_phase": Phase.INTAKE,
        "intake_data": {},
        "conversation_history": [],
        "response": "",
        "analysis_result": {},
        "sources": [],
        "conversation_id": str(uuid.uuid4()),
    }


def create_session() -> dict:
    """Create a new session and persist it."""
    session_id = str(uuid.uuid4())
    session = _default_session(session_id)

    # Try Redis first, fall back to in-memory
    if not set_session_data(session_id, session):
        _sessions[session_id] = session
        log.debug("[session] Created in-memory session: %s", session_id[:8])
    else:
        log.debug("[session] Created Redis session: %s", session_id[:8])

    return session


def get_session(session_id: str) -> Optional[dict]:
    """Retrieve an existing session by ID (Redis-first, memory fallback)."""
    # Try Redis
    data = get_session_data(session_id)
    if data is not None:
        log.debug("[session] Redis HIT: %s", session_id[:8])
        return data

    # Fallback to in-memory
    mem = _sessions.get(session_id)
    if mem is not None:
        log.debug("[session] Memory HIT: %s", session_id[:8])
        return mem

    log.debug("[session] MISS (not found): %s", session_id[:8])
    return None


def save_session(session_id: str, state: dict) -> None:
    """
    Persist the updated state back to the store.
    Merges partial updates on top of the existing session.
    """
    # Load existing session to merge (prevents wiping fields not in `state`)
    existing = get_session(session_id) or _default_session(session_id)
    merged = {**existing, **state, "session_id": session_id}

    # Cap conversation_history to last 20 messages to prevent unbounded Redis key growth
    if "conversation_history" in merged and len(merged["conversation_history"]) > 20:
        merged["conversation_history"] = merged["conversation_history"][-20:]
        log.debug("[session] Trimmed conversation_history to 20 entries for session %s", session_id[:8])

    # Try Redis first
    if not set_session_data(session_id, merged):
        # Fallback to in-memory
        _sessions[session_id] = merged
        log.debug("[session] Saved to memory: %s", session_id[:8])
    else:
        # Also keep in-memory as hot cache for same-process requests
        _sessions[session_id] = merged
        log.debug("[session] Saved to Redis: %s", session_id[:8])


def delete_session(session_id: str) -> None:
    """Remove a session from all stores."""
    delete_session_data(session_id)
    _sessions.pop(session_id, None)


def list_sessions() -> list[str]:
    """Return all active in-memory session IDs (for debugging)."""
    return list(_sessions.keys())
