"""
NyaayPath — Legal Document Ingestion Pipeline

Reads legal PDFs/text/JSON from raw_docs/, chunks them, detects language,
drops non-English chunks, generates 768-dim embeddings via Google Gemini,
and stores everything in PostgreSQL (pgvector).

Usage:
    python scripts/ingest_docs.py
"""

import os
import sys
import json
import time
import logging

from PyPDF2 import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from dotenv import load_dotenv

# Ensure the backend root is on the Python path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from app.db.database import SessionLocal
from app.models.legal_document import LegalDocument, EMBEDDING_DIM
from app.utils.language_utils import detect_language, validate_embedding

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
RAW_DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "legal_data", "raw_docs")
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
BATCH_SIZE = 10          # Commit every N chunks to avoid huge transactions
API_RETRY_ATTEMPTS = 3
API_RETRY_DELAY = 2      # seconds

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("ingest")


# ---------------------------------------------------------------------------
# Text Extraction
# ---------------------------------------------------------------------------
def extract_text_from_file(file_path: str) -> str:
    """Extract raw text from PDF, TXT, or JSON files."""
    ext = os.path.splitext(file_path)[1].lower()
    text = ""

    if ext == ".pdf":
        reader = PdfReader(file_path)
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
    elif ext == ".txt":
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
    elif ext == ".json":
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            text = json.dumps(data, indent=2)
    else:
        log.warning("Unsupported file type: %s", ext)

    return text


# ---------------------------------------------------------------------------
# Embedding with retry
# ---------------------------------------------------------------------------
def embed_with_retry(embeddings_model, text: str) -> list:
    """Call the embedding API with retry logic for transient failures."""
    for attempt in range(1, API_RETRY_ATTEMPTS + 1):
        try:
            vector = embeddings_model.embed_query(text)
            return vector
        except Exception as e:
            if attempt == API_RETRY_ATTEMPTS:
                raise
            log.warning(
                "Embedding API failed (attempt %d/%d): %s. Retrying in %ds...",
                attempt, API_RETRY_ATTEMPTS, str(e)[:120], API_RETRY_DELAY,
            )
            time.sleep(API_RETRY_DELAY)


# ---------------------------------------------------------------------------
# Main Ingestion
# ---------------------------------------------------------------------------
def ingest_documents():
    db = SessionLocal()

    # Initialize embedding model with explicit 768-dim output.
    # gemini-embedding-001 defaults to 3072 dims, but supports MRL truncation.
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        task_type="RETRIEVAL_DOCUMENT",
        output_dimensionality=EMBEDDING_DIM,  # Force 768 dims to match pgvector schema
    )

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
    )

    if not os.path.exists(RAW_DOCS_DIR):
        log.error("Directory %s does not exist. Create it and add documents.", RAW_DOCS_DIR)
        return

    supported_extensions = (".pdf", ".txt", ".json")
    files = [f for f in os.listdir(RAW_DOCS_DIR) if f.endswith(supported_extensions)]

    if not files:
        log.info("No documents found in %s", RAW_DOCS_DIR)
        return

    total_files = len(files)
    total_chunks_saved = 0
    total_chunks_skipped_lang = 0

    for file_idx, filename in enumerate(files, 1):
        file_path = os.path.join(RAW_DOCS_DIR, filename)
        act_name = os.path.splitext(filename)[0].replace("_", " ").title()

        # Skip if already ingested
        existing = db.query(LegalDocument).filter(LegalDocument.act_name == act_name).first()
        if existing:
            log.info("[%d/%d] Skipping '%s': already in database.", file_idx, total_files, act_name)
            continue

        log.info("[%d/%d] Processing '%s'...", file_idx, total_files, filename)
        raw_text = extract_text_from_file(file_path)
        if not raw_text.strip():
            log.warning("  No text extracted from %s. Skipping.", filename)
            continue

        chunks = text_splitter.split_text(raw_text)
        log.info("  Split into %d chunks. Filtering language & generating embeddings...", len(chunks))

        docs_batch = []
        file_saved = 0
        file_skipped = 0

        for i, chunk_text in enumerate(chunks):
            # --- Language Detection: drop non-English chunks ---
            lang = detect_language(chunk_text)
            if lang != "en":
                file_skipped += 1
                continue

            # --- Generate Embedding ---
            try:
                vector = embed_with_retry(embeddings, chunk_text)
            except Exception as e:
                log.error("  Failed to embed chunk %d after retries: %s", i + 1, e)
                continue

            # --- Dimension Validation ---
            try:
                validate_embedding(vector, EMBEDDING_DIM)
            except ValueError as e:
                log.error("  %s", e)
                log.error("  Aborting ingestion. Fix the embedding model configuration.")
                db.close()
                return

            doc = LegalDocument(
                act_name=act_name,
                section=f"Chunk {i + 1}",
                source_file=filename,
                language=lang,
                chunk_text=chunk_text,
                original_text=chunk_text,  # Same since we only keep English
                embedding=vector,
            )
            docs_batch.append(doc)
            file_saved += 1

            # Batch commit to avoid holding everything in memory
            if len(docs_batch) >= BATCH_SIZE:
                db.add_all(docs_batch)
                db.commit()
                log.info("  Committed batch (%d chunks so far)...", file_saved)
                docs_batch = []

        # Commit remaining chunks
        if docs_batch:
            db.add_all(docs_batch)
            db.commit()

        total_chunks_saved += file_saved
        total_chunks_skipped_lang += file_skipped
        log.info(
            "  Done: %d chunks saved, %d non-English chunks dropped.",
            file_saved, file_skipped,
        )

    db.close()

    log.info("=" * 60)
    log.info("INGESTION COMPLETE")
    log.info("  Total chunks saved to DB:      %d", total_chunks_saved)
    log.info("  Total non-English chunks dropped: %d", total_chunks_skipped_lang)
    log.info("=" * 60)


if __name__ == "__main__":
    ingest_documents()
