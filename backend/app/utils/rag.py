"""
NyaayPath — RAG Retrieval Utility

Given a user query, this module:
1. Generates a Gemini embedding for the query.
2. Runs a cosine-distance similarity search in PostgreSQL (pgvector).
3. Returns the top-k most relevant LegalDocument chunks with metadata.
"""

import os
import logging
from typing import List, Dict, Any

from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models.legal_document import LegalDocument, EMBEDDING_DIM

load_dotenv()

log = logging.getLogger("rag")

# ---------------------------------------------------------------------------
# Embedding model (singleton — reused across requests)
# ---------------------------------------------------------------------------
_embeddings_model = None

def get_embeddings_model() -> GoogleGenerativeAIEmbeddings:
    """Return a cached instance of the Gemini embedding model."""
    global _embeddings_model
    if _embeddings_model is None:
        _embeddings_model = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001",
            task_type="RETRIEVAL_QUERY",          # Use QUERY task type at search time
            output_dimensionality=EMBEDDING_DIM,  # Must match ingest (768)
        )
    return _embeddings_model


# ---------------------------------------------------------------------------
# Core Retrieval Function
# ---------------------------------------------------------------------------
def retrieve_legal_context(
    query: str,
    top_k: int = 5,
    act_name_filter: str | None = None,
    topic_filter: str | None = None,
    db: Session | None = None,
) -> List[Dict[str, Any]]:
    """
    Retrieve the most relevant legal document chunks for a user query.

    Args:
        query:            The user's natural-language question.
        top_k:            Number of top results to return (default: 5).
        act_name_filter:  Optional: restrict results to a specific Act.
        topic_filter:     Optional: restrict results to a specific topic tag.
        db:               Optional SQLAlchemy session (one will be created if not provided).

    Returns:
        A list of dicts with keys: act_name, section, topic, chunk_text, distance.
        Lower distance = more relevant (cosine distance: 0 = identical, 2 = opposite).
    """
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        # 1. Generate query embedding
        model = get_embeddings_model()
        query_vector = model.embed_query(query)

        if len(query_vector) != EMBEDDING_DIM:
            raise ValueError(
                f"Query embedding has {len(query_vector)} dims, expected {EMBEDDING_DIM}."
            )

        # 2. Build the pgvector cosine distance query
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
                "relevance_score": round(1 - float(dist), 4),  # 1 = perfect match
            })

        return results

    except Exception as e:
        log.error("RAG retrieval failed: %s", e)
        raise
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
