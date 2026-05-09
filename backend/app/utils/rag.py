"""
NyaayPath — RAG Retrieval Utility (Performance-Optimized)

Given a user query, this module:
1. Generates a Gemini embedding for the query (with LRU cache).
2. Runs a cosine-distance similarity search in PostgreSQL (pgvector).
3. Returns the top-k most relevant LegalDocument chunks with metadata.

Performance features:
- Embedding LRU cache (avoids redundant API calls for similar queries)
- HNSW index auto-creation for pgvector
- Detailed per-stage latency logging
- Timeout protection with graceful degradation
"""

import os
import re
import time
import hashlib
import logging
from typing import List, Dict, Any
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
import threading

from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.database import SessionLocal, engine
from app.models.legal_document import LegalDocument, EMBEDDING_DIM
from app.utils.redis_client import get_embedding, set_embedding

load_dotenv()

log = logging.getLogger("rag")

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
EMBEDDING_TIMEOUT_SECONDS = 15   # Max time for embedding generation
EMBEDDING_CACHE_SIZE = 128       # Max cached query embeddings

# ---------------------------------------------------------------------------
# Embedding Cache — Redis-backed with LRU in-memory fallback
# ---------------------------------------------------------------------------
class EmbeddingCache:
    """Redis-backed embedding cache with in-memory LRU fallback."""

    def __init__(self, maxsize: int = EMBEDDING_CACHE_SIZE):
        self._cache: OrderedDict[str, list] = OrderedDict()
        self._maxsize = maxsize
        self._hits = 0
        self._misses = 0
        self._redis_hits = 0
        self._lock = threading.Lock()

    def _normalize_key(self, query: str) -> str:
        normalized = re.sub(r'\s+', ' ', query.lower().strip())
        return hashlib.md5(normalized.encode()).hexdigest()

    def get(self, query: str) -> list | None:
        key = self._normalize_key(query)

        # 1. Check local in-memory LRU first (fastest)
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                self._hits += 1
                return self._cache[key]

        # 2. Check Redis (cross-worker persistence)
        redis_val = get_embedding(key)
        if redis_val is not None:
            with self._lock:
                self._cache[key] = redis_val
                self._cache.move_to_end(key)
                if len(self._cache) > self._maxsize:
                    self._cache.popitem(last=False)
                self._redis_hits += 1
                self._hits += 1
            log.debug("[RAG] Embedding Redis HIT for key=%s", key[:8])
            return redis_val

        with self._lock:
            self._misses += 1
        return None

    def put(self, query: str, vector: list) -> None:
        key = self._normalize_key(query)
        # Store in both Redis and local LRU
        set_embedding(key, vector)
        with self._lock:
            self._cache[key] = vector
            self._cache.move_to_end(key)
            if len(self._cache) > self._maxsize:
                self._cache.popitem(last=False)

    @property
    def stats(self) -> dict:
        with self._lock:
            total = self._hits + self._misses
            return {
                "size": len(self._cache),
                "hits": self._hits,
                "redis_hits": self._redis_hits,
                "misses": self._misses,
                "hit_rate": round(self._hits / total, 2) if total else 0.0,
            }


_embedding_cache = EmbeddingCache()

# ---------------------------------------------------------------------------
# Embedding model (singleton — reused across requests)
# ---------------------------------------------------------------------------
_embeddings_model = None
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="rag")

def get_embeddings_model() -> GoogleGenerativeAIEmbeddings:
    """Return a cached instance of the Gemini embedding model."""
    global _embeddings_model
    if _embeddings_model is None:
        _embeddings_model = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001",
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=EMBEDDING_DIM,
        )
    return _embeddings_model


def _get_query_embedding(query: str) -> list:
    """
    Get embedding for a query, using cache when possible.
    Falls back to Gemini API on cache miss.
    """
    # Check cache first
    cached = _embedding_cache.get(query)
    if cached is not None:
        log.info("[RAG] Embedding CACHE HIT (cache: %s)", _embedding_cache.stats)
        return cached

    # Cache miss — call Gemini
    model = get_embeddings_model()
    future = _executor.submit(model.embed_query, query)
    try:
        vector = future.result(timeout=EMBEDDING_TIMEOUT_SECONDS)
    except FuturesTimeoutError:
        future.cancel()
        raise TimeoutError(f"Embedding generation timed out after {EMBEDDING_TIMEOUT_SECONDS}s")

    # Store in cache
    _embedding_cache.put(query, vector)
    log.info("[RAG] Embedding CACHE MISS — stored (cache: %s)", _embedding_cache.stats)
    return vector


# ---------------------------------------------------------------------------
# HNSW Index Auto-Creation
# ---------------------------------------------------------------------------
_index_checked = False

def _ensure_hnsw_index():
    """Create HNSW index on legal_documents.embedding if it doesn't exist."""
    global _index_checked
    if _index_checked:
        return

    try:
        with engine.connect() as conn:
            # Check if index already exists
            result = conn.execute(text(
                "SELECT indexname FROM pg_indexes WHERE tablename = 'legal_documents' AND indexname = 'idx_legal_docs_embedding_hnsw'"
            ))
            if result.fetchone() is None:
                log.info("[RAG] Creating HNSW index on legal_documents.embedding...")
                conn.execute(text(
                    "CREATE INDEX idx_legal_docs_embedding_hnsw ON legal_documents "
                    "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
                ))
                conn.commit()
                log.info("[RAG] HNSW index created successfully.")
            else:
                log.info("[RAG] HNSW index already exists.")
        _index_checked = True
    except Exception as e:
        log.warning("[RAG] Could not create HNSW index (non-fatal): %s", e)
        _index_checked = True  # Don't retry on every request


# ---------------------------------------------------------------------------
# Retrieval Gating — skip RAG when not needed
# ---------------------------------------------------------------------------
_SKIP_RAG_PATTERNS = [
    r"^(ok|okay|yes|no|sure|thanks|thank you|got it|alright|hmm|hm)[\.\!\?]?$",
    r"^(hi|hello|hey|namaste)[\.\!\?]?$",
    r"^what (is|are) (you|your name|this|nyaaypath)",
    r"^(help|start|begin|let'?s go)$",
]

def should_skip_retrieval(message: str) -> bool:
    """
    Return True if the message is clearly non-legal (small talk, 
    acknowledgements) and doesn't need vector retrieval.
    """
    normalized = message.strip().lower()
    if len(normalized) < 5:
        return True
    for pattern in _SKIP_RAG_PATTERNS:
        if re.match(pattern, normalized, re.IGNORECASE):
            return True
    return False


# ---------------------------------------------------------------------------
# Core Retrieval Function
# ---------------------------------------------------------------------------
def retrieve_legal_context(
    query: str,
    top_k: int = 5,
    act_name_filter: str | None = None,
    topic_filter: str | None = None,
    db: Session | None = None,
    skip_gating: bool = False,
) -> List[Dict[str, Any]]:
    """
    Retrieve the most relevant legal document chunks for a user query.

    Args:
        query:            The user's natural-language question.
        top_k:            Number of top results to return (default: 5).
        act_name_filter:  Optional: restrict results to a specific Act.
        topic_filter:     Optional: restrict results to a specific topic tag.
        db:               Optional SQLAlchemy session.
        skip_gating:      If True, always run retrieval (bypass gating check).

    Returns:
        A list of dicts with keys: act_name, section, topic, chunk_text, distance.
        Returns empty list on timeout, failure, or gated skip.
    """
    total_start = time.time()

    # Retrieval gating — skip for non-legal messages
    if not skip_gating and should_skip_retrieval(query):
        log.info("[RAG] Retrieval GATED (non-legal message). Skipping.")
        return []

    # Ensure HNSW index exists (checked once per process lifetime)
    _ensure_hnsw_index()

    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        # 1. Generate query embedding (cached)
        log.info("[RAG] Generating query embedding...")
        embed_start = time.time()
        query_vector = _get_query_embedding(query)
        embed_elapsed = round((time.time() - embed_start) * 1000)
        log.info("[RAG] Embedding ready in %dms (dims=%d).", embed_elapsed, len(query_vector))

        if len(query_vector) != EMBEDDING_DIM:
            raise ValueError(
                f"Query embedding has {len(query_vector)} dims, expected {EMBEDDING_DIM}."
            )

        # 2. Build the pgvector cosine distance query
        log.info("[RAG] Executing pgvector similarity search (top_k=%d)...", top_k)
        db_start = time.time()

        distance_expr = LegalDocument.embedding.cosine_distance(query_vector).label("distance")

        stmt = (
            db.query(LegalDocument, distance_expr)
            .order_by(distance_expr)
            .limit(top_k)
        )

        # 3. Apply optional metadata filters
        if act_name_filter:
            stmt = stmt.filter(LegalDocument.act_name.ilike(f"%{act_name_filter}%"))
        if topic_filter:
            stmt = stmt.filter(LegalDocument.topic == topic_filter)

        rows = stmt.all()
        db_elapsed = round((time.time() - db_start) * 1000)
        log.info("[RAG] pgvector returned %d chunks in %dms.", len(rows), db_elapsed)

        # 4. Format results
        results = []
        for doc, dist in rows:
            results.append({
                "id": doc.id,
                "act_name": doc.act_name,
                "section": doc.section,
                "topic": doc.topic or "general",
                "jurisdiction": doc.jurisdiction or "India",
                "doc_type": doc.doc_type or "statute",
                "source_file": doc.source_file,
                "chunk_text": doc.chunk_text,
                "distance": round(float(dist), 4),
                "relevance_score": round(1 - float(dist), 4),
            })

        total_elapsed = round((time.time() - total_start) * 1000)
        log.info(
            "[RAG] Complete: %d chunks, total=%dms (embed=%dms, db=%dms).",
            len(results), total_elapsed, embed_elapsed, db_elapsed
        )

        if results:
            scores = [r["relevance_score"] for r in results]
            log.info(
                "[RAG] Relevance: min=%.3f, max=%.3f, avg=%.3f",
                min(scores), max(scores), sum(scores) / len(scores)
            )

        return results

    except TimeoutError as e:
        total_elapsed = round((time.time() - total_start) * 1000)
        log.error("[RAG] TIMEOUT after %dms: %s", total_elapsed, e)
        return []
    except Exception as e:
        total_elapsed = round((time.time() - total_start) * 1000)
        log.error("[RAG] FAILED after %dms: %s", total_elapsed, e)
        return []
    finally:
        if close_db:
            db.close()


# ---------------------------------------------------------------------------
# Context Formatter (for LLM prompt injection)
# ---------------------------------------------------------------------------
def format_context_for_prompt(chunks: List[Dict[str, Any]]) -> str:
    """
    Format retrieved chunks into a clean string block for LLM system prompts.
    Each chunk is clearly attributed with its source Act and section.
    """
    if not chunks:
        return "No relevant legal context was found for this query."

    lines = []
    for i, chunk in enumerate(chunks, 1):
        lines.append(
            f"[Source {i}] {chunk['act_name']} — {chunk['section']}\n"
            f"{chunk['chunk_text']}\n"
        )

    return "\n".join(lines)
