"""
NyaayPath — Redis Client Utility

Provides a unified interface for Redis-backed persistence with a transparent
fallback to in-memory mode when Redis is unavailable (local dev, CI, etc.).

Key Features:
  - Connection pooling (thread-safe, reused across requests)
  - Graceful degradation to in-memory mode on connect failure
  - Structured logging: latency, hit/miss, reconnect attempts
  - TTL strategy for sessions and embedding cache

Environment Variables:
  REDIS_URL          : Redis connection string (default: redis://localhost:6379)
  REDIS_ENABLED      : Set to "false" to force in-memory mode (default: "true")
  REDIS_SESSION_TTL  : Session expiry in seconds (default: 3600 = 1 hour)
  REDIS_EMBED_TTL    : Embedding cache expiry in seconds (default: 86400 = 24 hrs)
"""

import json
import logging
import os
import time
from typing import Any, Optional

log = logging.getLogger("redis_client")

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
_raw_redis_url = os.getenv("REDIS_URL", "").strip()
REDIS_URL = _raw_redis_url or "redis://localhost:6379"
# Enable Redis only when REDIS_URL is configured or REDIS_ENABLED is explicitly set
_env_redis_enabled = os.getenv("REDIS_ENABLED")
if _env_redis_enabled is not None:
    REDIS_ENABLED = _env_redis_enabled.lower() == "true"
else:
    REDIS_ENABLED = bool(_raw_redis_url)
REDIS_SESSION_TTL = int(os.getenv("REDIS_SESSION_TTL", "3600"))    # 1 hour
REDIS_EMBED_TTL = int(os.getenv("REDIS_EMBED_TTL", "86400"))       # 24 hours

# Key namespace prefixes to prevent cross-contamination
_NS_SESSION = "nyaay:session:"
_NS_EMBED   = "nyaay:embed:"

# ---------------------------------------------------------------------------
# Redis connection pool (lazy-initialized)
# ---------------------------------------------------------------------------
_redis_client = None
_redis_available = False


def _get_redis():
    """
    Return a live Redis client using a connection pool.
    Returns None if Redis is disabled or unavailable.
    """
    global _redis_client, _redis_available

    if not REDIS_ENABLED:
        return None

    if _redis_client is not None:
        return _redis_client

    try:
        import redis
        pool = redis.ConnectionPool.from_url(
            REDIS_URL,
            max_connections=20,
            decode_responses=True,
            socket_connect_timeout=2,   # Fail fast on dev
            socket_timeout=2,
        )
        client = redis.Redis(connection_pool=pool)
        client.ping()  # Validate connection immediately
        _redis_client = client
        _redis_available = True
        log.info("[Redis] Connected successfully to %s", REDIS_URL)
        return _redis_client
    except Exception as e:
        _redis_available = False
        log.warning("[Redis] Connection FAILED — falling back to in-memory mode. Reason: %s", e)
        return None


def is_redis_available() -> bool:
    """Returns True if Redis is connected and available."""
    return _redis_available


# ---------------------------------------------------------------------------
# In-Memory Fallback Store
# ---------------------------------------------------------------------------
_in_memory_store: dict[str, Any] = {}


def _mem_get(key: str) -> Optional[str]:
    return _in_memory_store.get(key)


def _mem_set(key: str, value: str, ttl: int = 0) -> None:
    _in_memory_store[key] = value


def _mem_delete(key: str) -> None:
    _in_memory_store.pop(key, None)


# ---------------------------------------------------------------------------
# Generic Get/Set/Delete (handles Redis or in-memory transparently)
# ---------------------------------------------------------------------------
def cache_set(key: str, value: Any, ttl: int = REDIS_SESSION_TTL) -> bool:
    """
    Serialize and store a value. Returns True on success.
    Falls back to in-memory silently on Redis failure.
    """
    serialized = json.dumps(value, ensure_ascii=False)
    t0 = time.time()

    client = _get_redis()
    if client:
        try:
            client.set(key, serialized, ex=ttl)
            log.debug("[Redis] SET %s | ttl=%ds | latency=%dms", key, ttl, round((time.time()-t0)*1000))
            return True
        except Exception as e:
            log.warning("[Redis] SET FAILED for key=%s: %s — falling back to in-memory", key, e)

    _mem_set(key, serialized, ttl)
    return True


def cache_get(key: str) -> Optional[Any]:
    """
    Retrieve and deserialize a stored value. Returns None on miss or error.
    """
    t0 = time.time()

    client = _get_redis()
    if client:
        try:
            raw = client.get(key)
            latency = round((time.time()-t0)*1000)
            if raw is not None:
                log.debug("[Redis] GET HIT %s | latency=%dms", key, latency)
                return json.loads(raw)
            log.debug("[Redis] GET MISS %s | latency=%dms", key, latency)
            return None
        except Exception as e:
            log.warning("[Redis] GET FAILED for key=%s: %s — falling back to in-memory", key, e)

    raw = _mem_get(key)
    return json.loads(raw) if raw is not None else None


def cache_delete(key: str) -> bool:
    """Delete a key from cache."""
    client = _get_redis()
    if client:
        try:
            client.delete(key)
            return True
        except Exception as e:
            log.warning("[Redis] DELETE FAILED for key=%s: %s", key, e)

    _mem_delete(key)
    return True


# ---------------------------------------------------------------------------
# Session Namespaced Helpers
# ---------------------------------------------------------------------------
def session_key(session_id: str) -> str:
    return f"{_NS_SESSION}{session_id}"


def get_session_data(session_id: str) -> Optional[dict]:
    return cache_get(session_key(session_id))


def set_session_data(session_id: str, data: dict) -> bool:
    return cache_set(session_key(session_id), data, ttl=REDIS_SESSION_TTL)


def delete_session_data(session_id: str) -> bool:
    return cache_delete(session_key(session_id))


# ---------------------------------------------------------------------------
# Embedding Cache Namespaced Helpers
# ---------------------------------------------------------------------------
def embed_key(query_hash: str) -> str:
    return f"{_NS_EMBED}{query_hash}"


def get_embedding(query_hash: str) -> Optional[list]:
    return cache_get(embed_key(query_hash))


def set_embedding(query_hash: str, vector: list) -> bool:
    return cache_set(embed_key(query_hash), vector, ttl=REDIS_EMBED_TTL)
