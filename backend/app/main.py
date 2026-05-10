import os
import logging
import warnings
import time
from contextlib import asynccontextmanager

# Suppress startup deprecation warnings for cleaner logs
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=PendingDeprecationWarning)
warnings.filterwarnings("ignore", message=".*allowed_objects.*")
warnings.filterwarnings("ignore", message=".*PydanticDeprecatedSince20.*")

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware
from pydantic import BaseModel, Field
from typing import Optional
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from app.middleware.language_middleware import LanguageMiddleware

# ---------------------------------------------------------------------------
# Environment Variable Validation (fail fast on startup if critical vars missing)
# ---------------------------------------------------------------------------
_REQUIRED_ENV_VARS = ["DATABASE_URL", "GOOGLE_API_KEY", "GROQ_API_KEY"]

def _validate_env() -> list[str]:
    """Return list of missing required env vars."""
    missing = [k for k in _REQUIRED_ENV_VARS if not os.getenv(k)]
    return missing

# ---------------------------------------------------------------------------
# Monitoring Setup
# ---------------------------------------------------------------------------
from app.utils.monitoring import (
    configure_logging, log_event, timed,
    record_request, metrics_app, PROMETHEUS_AVAILABLE,
    RequestContext
)

# ---------------------------------------------------------------------------
# Rate Limiter Setup
# ---------------------------------------------------------------------------
RATE_LIMIT_CHAT   = os.getenv("RATE_LIMIT_CHAT", "20/minute")
RATE_LIMIT_SEARCH = os.getenv("RATE_LIMIT_SEARCH", "30/minute")

limiter = Limiter(key_func=get_remote_address, default_limits=[])

# ---------------------------------------------------------------------------
# Lifespan: startup validation + shutdown cleanup
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── STARTUP ──────────────────────────────────────────────────────────────
    configure_logging()
    log = logging.getLogger("startup")

    missing = _validate_env()
    if missing:
        log.error("[STARTUP] FATAL — missing required environment variables: %s", missing)
        raise RuntimeError(f"Missing required environment variables: {missing}")

    log.info("[STARTUP] NyaayPath API starting. ENV validation passed.")
    log.info("[STARTUP] Prometheus metrics: %s", "enabled" if PROMETHEUS_AVAILABLE else "disabled")
    log.info("[STARTUP] Log format: %s", os.getenv("LOG_FORMAT", "text"))

    yield  # ── Application runs here ──────────────────────────────────────

    # ── SHUTDOWN ─────────────────────────────────────────────────────────────
    log.info("[SHUTDOWN] Graceful shutdown initiated...")
    # Cleanup: Redis connection pool
    try:
        from app.utils.redis_client import _redis_client
        if _redis_client is not None:
            _redis_client.close()
            log.info("[SHUTDOWN] Redis connection closed.")
    except Exception as e:
        log.warning("[SHUTDOWN] Redis close error (non-fatal): %s", e)
    # Cleanup: LLM thread pool
    try:
        from app.utils.llm import _executor
        _executor.shutdown(wait=False)
        log.info("[SHUTDOWN] LLM ThreadPoolExecutor shutdown.")
    except Exception as e:
        log.warning("[SHUTDOWN] LLM executor shutdown error (non-fatal): %s", e)
    # Cleanup: RAG thread pool
    try:
        from app.utils.rag import _executor as rag_executor
        rag_executor.shutdown(wait=False)
        log.info("[SHUTDOWN] RAG ThreadPoolExecutor shutdown.")
    except Exception as e:
        log.warning("[SHUTDOWN] RAG executor shutdown error (non-fatal): %s", e)
    log.info("[SHUTDOWN] NyaayPath API shutdown complete.")

# ---------------------------------------------------------------------------
# Secure Headers Middleware
# ---------------------------------------------------------------------------
class SecureHeadersMiddleware(BaseHTTPMiddleware):
    """Inject security headers into every response."""
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        # HSTS: only set on HTTPS deployments (safe to include always)
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

# ---------------------------------------------------------------------------
# App Initialization
# ---------------------------------------------------------------------------
app = FastAPI(
    title="NyaayPath API",
    description="Backend for NyaayPath Legal AI Agent",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(SecureHeadersMiddleware)

# IMPORTANT: Add CORS middleware BEFORE registering exception handlers.
# Exception handlers bypass middleware, so we must manually inject CORS
# headers inside each handler for errors that occur before a response is sent.
_CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Credentials": "true",
    "Access-Control-Allow-Methods": "*",
    "Access-Control-Allow-Headers": "*",
}

# TODO [SECURITY]: CORS currently allows all origins (`*`) for local development.
# Before production launch, restrict to the confirmed frontend domain:
#   allow_origins=["https://nyaaypath.in", "http://localhost:5173"]
# Ticket: Tighten CORS origins once production domain is confirmed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Prometheus metrics endpoint (if prometheus_client is installed)
if PROMETHEUS_AVAILABLE and metrics_app:
    app.mount("/metrics", metrics_app)

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    """Return a frontend-safe JSON 429 instead of the default HTML response."""
    return JSONResponse(
        status_code=429,
        content={
            "reply": "You are sending too many requests. Please wait a moment before trying again.",
            "state": "INTAKE",
            "ui_hint": "error",
            "is_complete": False,
            "confidence": 0.0,
            "sources": [],
            "collected_data": {},
            "model_used": "unknown",
            "conversation_id": "",
            "next_step": "Please wait and retry.",
            "meta": {"error": "rate_limited"},
            "error": str(exc.detail),
        },
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Credentials": "true",
            "Retry-After": "60",
        }
    )

# Language header resolution — must be added AFTER CORSMiddleware
app.add_middleware(LanguageMiddleware)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Override the default 422 handler so that CORS headers are always present.
    Without this, the browser blocks 422 responses and the frontend sees a
    generic network error instead of the actual validation message.
    """
    errors = exc.errors()
    # Surface the first human-readable error message
    first_msg = errors[0].get("msg", "Validation error") if errors else "Validation error"
    return JSONResponse(
        status_code=422,
        content={
            "detail": first_msg,
            "errors": errors,
        },
        headers=_CORS_HEADERS,
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error"},
        headers=_CORS_HEADERS,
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
from app.routers import cases, auth, procedure, procedure_tracking, documents, documents_v2, intake_classifier
from app.models import case_step_progress  # ensures table is registered with Base

app.include_router(cases.router)
app.include_router(auth.router)
app.include_router(procedure.router)
app.include_router(procedure_tracking.router)
app.include_router(documents.router)
app.include_router(documents_v2.router)
app.include_router(intake_classifier.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to NyaayPath API"}


@app.get("/health", tags=["ops"], summary="Liveness probe")
def health_check():
    """
    Lightweight liveness check. Returns 200 if the application process is alive.
    Use this for Kubernetes/ECS liveness probes.
    Does NOT check external dependencies.
    """
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/ready", tags=["ops"], summary="Readiness probe")
def readiness_check():
    """
    Readiness check for Kubernetes/ECS.
    Verifies:
      - Required environment variables are set
      - PostgreSQL connectivity
      - Redis connectivity (non-fatal if Redis is disabled)

    NOTE: Does NOT call the Gemini or Groq APIs — only verifies that
    the required API keys are present in the environment.
    Returns 200 if ready, 503 if a critical dependency is unavailable.
    """
    status = {}
    overall_ok = True

    # 1. Environment variable check
    missing_env = _validate_env()
    status["env_vars"] = {
        "ok": len(missing_env) == 0,
        "missing": missing_env,
        "google_api_key": bool(os.getenv("GOOGLE_API_KEY")),
        "groq_api_key": bool(os.getenv("GROQ_API_KEY")),
        "database_url": bool(os.getenv("DATABASE_URL")),
    }
    if missing_env:
        overall_ok = False

    # 2. PostgreSQL connectivity check
    try:
        from app.db.database import engine
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        status["database"] = {"ok": True, "detail": "PostgreSQL connected"}
    except Exception as e:
        status["database"] = {"ok": False, "detail": str(e)[:100]}
        overall_ok = False

    # 3. Redis connectivity check (non-fatal — Redis is optional)
    try:
        from app.utils.redis_client import _get_redis, is_redis_available
        client = _get_redis()
        if client:
            client.ping()
            status["redis"] = {"ok": True, "detail": "Redis connected"}
        else:
            status["redis"] = {"ok": True, "detail": "Redis disabled (in-memory fallback active)"}
    except Exception as e:
        # Redis failure is non-fatal — we fall back to in-memory
        status["redis"] = {"ok": True, "detail": f"Redis unavailable, using in-memory fallback: {str(e)[:80]}"}

    http_status = 200 if overall_ok else 503
    return JSONResponse(
        status_code=http_status,
        content={
            "ready": overall_ok,
            "components": status,
        }
    )


@app.post("/api/search", response_model=SearchResponse, summary="Semantic Legal Search")
@limiter.limit(RATE_LIMIT_SEARCH)
def search_legal_context(request: Request, body: SearchRequest):
    """
    Accepts a natural-language query and returns the most relevant legal
    document chunks from the pgvector database using cosine similarity.

    This endpoint is used internally by the LangGraph agent during the
    ANALYSIS phase to retrieve applicable law before generating a response.
    """
    try:
        from app.utils.rag import retrieve_legal_context, format_context_for_prompt

        chunks = retrieve_legal_context(
            query=body.query,
            top_k=body.top_k,
            act_name_filter=body.act_name_filter,
            topic_filter=body.topic_filter,
        )

        formatted = format_context_for_prompt(chunks)

        return SearchResponse(
            query=body.query,
            total_results=len(chunks),
            results=chunks,
            formatted_context=formatted,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"RAG retrieval failed: {str(e)}"
        )


# ---------------------------------------------------------------------------
# Chat Schemas
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="User's message.")
    session_id: Optional[str] = Field(default=None, description="Existing session ID. Omit to start a new conversation.")
    language: Optional[str] = Field(default=None, description="User's preferred language code ('en' | 'hi'). Falls back to X-Language header.")


class ChatResponse(BaseModel):
    model_config = {"protected_namespaces": ()}
    # Strict core fields required by API contract
    reply: str
    state: str = Field(pattern="^(INTAKE|ANALYSIS|DOCUMENT_GEN|GUIDANCE)$")
    collected_data: dict = Field(default_factory=dict)
    next_step: str
    confidence: float = Field(ge=0.0, le=1.0)
    sources: list = Field(default_factory=list)
    model_used: str = Field(pattern="^(gemini|groq|unknown)$", default="unknown")
    conversation_id: str
    meta: dict = Field(default_factory=dict)
    ui_hint: str = Field(default="ask_input")  # Frontend rendering hint
    is_complete: bool = Field(default=False)    # True when final result is ready
    
    # Backward compatibility fields (optional)
    session_id: Optional[str] = None
    disclaimer: str = "This is legal information, not legal advice."
    response: Optional[str] = None
    current_phase: Optional[str] = None
    intake_progress: Optional[dict] = None
    analysis_result: Optional[dict] = None


def format_chat_response(
    session_id: str,
    result: dict,
    progress: dict = None,
    error: bool = False,
    meta: dict = None
) -> ChatResponse:
    """
    Standardize all agent outputs into a unified, frontend-safe Pydantic response.
    If error=True, returns the safe fallback response.
    """
    from app.agent.state import Phase
    import uuid
    
    # Defensive defaults for inputs
    result = result or {}
    meta = meta or {}
    
    # Ensure conversation_id exists or generate one
    conv_id = result.get("conversation_id")
    if not conv_id:
        conv_id = str(uuid.uuid4())
        
    if error:
        return ChatResponse(
            session_id=session_id,
            reply="Something went wrong. Please try again.",
            state=Phase.INTAKE,
            collected_data={},
            next_step="Retry",
            confidence=0.0,
            sources=[],
            model_used="unknown",
            conversation_id=conv_id,
            meta=meta,
            ui_hint="error",
            is_complete=False,
            # Aliases
            response="Something went wrong. Please try again.",
            current_phase=Phase.INTAKE,
        )

    # 1. Defensively parse confidence (handle None or malformed strings)
    try:
        raw_conf = float(result.get("confidence", 1.0))
    except (ValueError, TypeError):
        raw_conf = 0.5
    clamped_conf = max(0.0, min(1.0, raw_conf))

    # 2. Defensively extract state and derive UI hints
    state_val = result.get("current_phase") or Phase.INTAKE
    
    if state_val == Phase.INTAKE:
        ui_hint = "ask_input"
        is_complete = False
    elif state_val == Phase.ANALYSIS:
        ui_hint = "show_analysis"
        is_complete = False
    elif state_val in (Phase.GUIDANCE, Phase.DOCUMENT_GEN):
        ui_hint = "show_result"
        is_complete = True
    else:
        ui_hint = "processing"
        is_complete = False

    # 3. Defensively parse model_used
    raw_model = str(result.get("model_used", "")).lower()
    if "gemini" in raw_model:
        model_normalized = "gemini"
    elif "groq" in raw_model:
        model_normalized = "groq"
    else:
        model_normalized = "unknown"

    # 4. Defensively ensure collections are proper types
    collected_data = result.get("intake_data")
    if not isinstance(collected_data, dict):
        collected_data = {}
        
    sources = result.get("sources")
    if not isinstance(sources, list):
        sources = []

    reply_text = str(result.get("response", "")) or "I'm sorry, I couldn't generate a response."
    next_step_text = str(result.get("next_step", "")) or "Waiting for input."

    return ChatResponse(
        session_id=session_id,
        reply=reply_text,
        state=state_val,
        collected_data=collected_data,
        next_step=next_step_text,
        confidence=clamped_conf,
        sources=sources,
        model_used=model_normalized,
        conversation_id=str(result.get("conversation_id", conv_id)),
        meta=meta,
        ui_hint=ui_hint,
        is_complete=is_complete,
        # Aliases (for backward compatibility)
        response=reply_text,
        current_phase=state_val,
        intake_progress=progress,
        analysis_result=result.get("analysis_result") if isinstance(result.get("analysis_result"), dict) else None,
    )


# ---------------------------------------------------------------------------
# Chat Endpoint
# ---------------------------------------------------------------------------
@app.post("/api/chat", response_model=ChatResponse, summary="Conversational Legal Agent")
@limiter.limit(RATE_LIMIT_CHAT)
def chat(request: Request, body: ChatRequest):
    """
    Main conversational endpoint for NyaayPath.

    - If no session_id is provided, a new session starts in INTAKE phase.
    - The agent collects complaint details, then auto-transitions to ANALYSIS.
    - After analysis, the agent enters GUIDANCE for follow-up questions.
    """
    import time
    import uuid
    from app.agent.session import create_session, get_session, save_session
    from app.agent.graph import agent_graph
    from app.agent.state import Phase, intake_progress
    from app.utils.language_context import resolve_language

    request_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    log_api = logging.getLogger("api")

    try:
        # Load or create session
        session = None
        if body.session_id:
            session = get_session(body.session_id)
        if session is None:
            session = create_session()

        session_id = session["session_id"]
        current_phase = session.get("current_phase", Phase.INTAKE)

        # Resolve language: request body takes priority, then X-Language header, then session default
        resolved_language = resolve_language(
            body.language or getattr(request.state, "language", None) or session.get("language", "en")
        )

        # Ensure conversation_id persists across turns in a session
        conversation_id = session.get("conversation_id", str(uuid.uuid4()))

        log_api.info(
            "[req:%s] START | session=%s | conv=%s | phase=%s | msg_len=%d",
            request_id, session_id[:8], conversation_id[:8], current_phase, len(body.message)
        )

        # Build the input state for LangGraph
        graph_input = {
            "user_message": body.message,
            "current_phase": current_phase,
            "intake_data": session.get("intake_data", {}),
            "conversation_history": session.get("conversation_history", [])
                + [{"role": "user", "content": body.message}],
            "response": "",
            "analysis_result": session.get("analysis_result", {}),
            "sources": [],
            "conversation_id": conversation_id,
            "language": resolved_language,
        }

        # Run the LangGraph agent
        t_graph = time.time()
        result = agent_graph.invoke(graph_input)
        graph_ms = round((time.time() - t_graph) * 1000)

        # Persist updated state back to session
        new_phase = result.get("current_phase", Phase.INTAKE)
        save_session(session_id, {
            "current_phase": new_phase,
            "intake_data": result.get("intake_data", {}),
            "conversation_history": result.get("conversation_history", []),
            "analysis_result": result.get("analysis_result", {}),
            "sources": result.get("sources", []),
            "confidence": result.get("confidence", 1.0),
            "next_step": result.get("next_step", ""),
            "model_used": result.get("model_used", ""),
            "conversation_id": conversation_id,
            "language": resolved_language,
        })

        # Build progress info if still in INTAKE
        progress = None
        if new_phase == Phase.INTAKE:
            progress = intake_progress(result.get("intake_data", {}))

        # Derive model and fallback info for meta
        raw_model = result.get("model_used", "")
        model_normalized = "gemini" if "gemini" in raw_model.lower() else "groq" if "groq" in raw_model.lower() else "unknown"
        fallback_triggered = model_normalized == "groq"
        retrieved_chunks = len(result.get("sources", []))
        total_ms = round((time.time() - start_time) * 1000)

        log_api.info(
            "[req:%s] DONE | phase=%s→%s | model=%s | fallback=%s | chunks=%d | graph=%dms | total=%dms",
            request_id, current_phase, new_phase, model_normalized,
            fallback_triggered, retrieved_chunks, graph_ms, total_ms
        )

        meta = {
            "request_id": request_id,
            "conversation_id": conversation_id,
            "latency_ms": total_ms,
            "graph_latency_ms": graph_ms,
            "retrieved_chunks": retrieved_chunks,
            "model_used": model_normalized,
            "fallback_triggered": fallback_triggered,
            "phase_transition": f"{current_phase}→{new_phase}",
        }

        # Record Prometheus metrics
        record_request(
            endpoint="/api/chat",
            status=200,
            latency_s=(time.time() - start_time),
            model=model_normalized,
            fallback=fallback_triggered,
            chunks=retrieved_chunks,
        )
        log_event("chat_success", RequestContext(
            request_id=request_id,
            session_id=session_id,
            conversation_id=conversation_id,
            phase=str(new_phase),
        ), model=model_normalized, fallback=fallback_triggered,
            latency_ms=total_ms, chunks=retrieved_chunks)

        return format_chat_response(session_id, result, progress, meta=meta)

    except Exception as e:
        total_ms = round((time.time() - start_time) * 1000)
        log_api.error(
            "[req:%s] ERROR after %dms: %s", request_id, total_ms, str(e), exc_info=True
        )
        # Return strict fallback — frontend never sees a 500
        record_request(endpoint="/api/chat", status=500, latency_s=(time.time() - start_time))
        log_event("chat_error", error=str(e)[:100], latency_ms=total_ms)
        return format_chat_response(
            session_id=body.session_id or "error_session",
            result={},
            error=True,
            meta={"request_id": request_id, "latency_ms": total_ms, "error": str(e)[:100]}
        )
