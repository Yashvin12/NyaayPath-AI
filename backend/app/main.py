from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI(
    title="NyaayPath API",
    description="Backend for NyaayPath Legal AI Agent",
    version="1.0.0"
)

# CORS config
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------
class SearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=1000, description="The user's legal question.")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of results to return.")
    act_name_filter: Optional[str] = Field(default=None, description="Restrict to a specific Act name.")
    topic_filter: Optional[str] = Field(default=None, description="Restrict to a specific topic tag.")


class ChunkResult(BaseModel):
    id: int
    act_name: str
    section: str
    topic: str
    jurisdiction: str
    doc_type: str
    source_file: str
    chunk_text: str
    distance: float
    relevance_score: float


class SearchResponse(BaseModel):
    query: str
    total_results: int
    results: list[ChunkResult]
    formatted_context: str


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/")
def read_root():
    return {"message": "Welcome to NyaayPath API"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/api/search", response_model=SearchResponse, summary="Semantic Legal Search")
def search_legal_context(request: SearchRequest):
    """
    Accepts a natural-language query and returns the most relevant legal
    document chunks from the pgvector database using cosine similarity.

    This endpoint is used internally by the LangGraph agent during the
    ANALYSIS phase to retrieve applicable law before generating a response.
    """
    try:
        from app.utils.rag import retrieve_legal_context, format_context_for_prompt

        chunks = retrieve_legal_context(
            query=request.query,
            top_k=request.top_k,
            act_name_filter=request.act_name_filter,
            topic_filter=request.topic_filter,
        )

        formatted = format_context_for_prompt(chunks)

        return SearchResponse(
            query=request.query,
            total_results=len(chunks),
            results=chunks,
            formatted_context=formatted,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"RAG retrieval failed: {str(e)}"
        )
