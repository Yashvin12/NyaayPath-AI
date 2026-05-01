from sqlalchemy import Column, Integer, String
from pgvector.sqlalchemy import Vector
from app.db.database import Base


# Embedding dimension constant — must match the output_dimensionality
# configured in the embedding model. gemini-embedding-001 supports
# 768, 1536, or 3072. We use 768 for cost/speed efficiency.
EMBEDDING_DIM = 768


class LegalDocument(Base):
    __tablename__ = "legal_documents"

    id = Column(Integer, primary_key=True, index=True)
    act_name = Column(String, index=True)       # e.g., "Consumer Protection Act 2019"
    section = Column(String)                    # e.g., "Chunk 1", "Section 35"
    jurisdiction = Column(String, index=True)   # e.g., "India", "Maharashtra"
    topic = Column(String, index=True)          # e.g., "refund", "defective_product"
    doc_type = Column(String)                   # e.g., "statute", "procedure"
    source_file = Column(String)                # Original filename for traceability
    language = Column(String, default="en")     # Detected language of the chunk

    # The normalized English text used for embeddings
    chunk_text = Column(String, nullable=False)

    # The original raw text (before any normalization)
    original_text = Column(String, nullable=True)

    # The vector embedding (768 dimensions via gemini-embedding-001 + output_dimensionality=768)
    embedding = Column(Vector(EMBEDDING_DIM))
