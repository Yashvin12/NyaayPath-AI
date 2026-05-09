"""
NyaayPath — Monitoring & Observability Utility

Provides production-grade instrumentation:
  - Structured JSON logging (toggled via LOG_FORMAT=json env var)
  - Timing context manager for per-stage latency tracking
  - Prometheus metrics (request count, latency histograms, LLM fallback counter)
  - log_event() helper that emits consistent structured log dicts
  - RequestContext dataclass for carrying trace IDs through the call chain

Environment Variables:
  LOG_FORMAT   : "json" for production JSON logs, "text" for human-readable (default: "text")
  LOG_LEVEL    : Python log level string (default: "INFO")
"""

import logging
import logging.config
import os
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
LOG_FORMAT = os.getenv("LOG_FORMAT", "text").lower()
LOG_LEVEL  = os.getenv("LOG_LEVEL", "INFO").upper()

# ---------------------------------------------------------------------------
# JSON Log Formatter (for production log aggregators: CloudWatch, Datadog, etc.)
# ---------------------------------------------------------------------------
class JsonFormatter(logging.Formatter):
    """Emit each log record as a single-line JSON object."""

    def format(self, record: logging.LogRecord) -> str:
        import json
        log_obj = {
            "timestamp":  self.formatTime(record, self.datefmt),
            "level":      record.levelname,
            "logger":     record.name,
            "message":    record.getMessage(),
            "module":     record.module,
            "funcName":   record.funcName,
            "lineno":     record.lineno,
        }
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
        # Merge any extra structured fields passed via extra={}
        for key, val in record.__dict__.items():
            if key not in logging.LogRecord.__dict__ and not key.startswith("_"):
                log_obj[key] = val
        return json.dumps(log_obj, ensure_ascii=False, default=str)


def configure_logging() -> None:
    """
    Configure the root logger for the application.
    Called once at FastAPI lifespan startup.
    """
    handler = logging.StreamHandler()
    if LOG_FORMAT == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)-12s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S"
        ))

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

    # Suppress noisy third-party loggers
    for noisy in ("httpx", "httpcore", "urllib3", "langchain", "google"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


# ---------------------------------------------------------------------------
# Request Context — carries trace IDs across the call chain
# ---------------------------------------------------------------------------
@dataclass
class RequestContext:
    """Immutable trace context for a single API request."""
    request_id:      str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    session_id:      Optional[str] = None
    conversation_id: Optional[str] = None
    phase:           Optional[str] = None

    def as_dict(self) -> dict:
        return {
            "request_id":      self.request_id,
            "session_id":      self.session_id[:8] if self.session_id else None,
            "conversation_id": self.conversation_id[:8] if self.conversation_id else None,
            "phase":           self.phase,
        }


# ---------------------------------------------------------------------------
# Structured Event Logger
# ---------------------------------------------------------------------------
_monitor_log = logging.getLogger("monitor")


def log_event(event: str, ctx: Optional[RequestContext] = None, **kwargs) -> None:
    """
    Emit a single structured log entry.

    Usage:
        log_event("llm_fallback", ctx, model="groq", latency_ms=450)
    """
    payload = {"event": event}
    if ctx:
        payload.update(ctx.as_dict())
    payload.update(kwargs)
    _monitor_log.info("[MONITOR] %s", payload)


# ---------------------------------------------------------------------------
# Timing Context Manager
# ---------------------------------------------------------------------------
@contextmanager
def timed(label: str, ctx: Optional[RequestContext] = None, logger: Optional[logging.Logger] = None):
    """
    Context manager that measures and logs execution time for a named stage.

    Usage:
        with timed("rag_retrieval", ctx) as t:
            chunks = retrieve_legal_context(query)
        # After block: t.elapsed_ms is available
    """
    log = logger or _monitor_log
    t0 = time.time()

    class Timer:
        elapsed_ms: int = 0

    timer = Timer()
    log.debug("[TIMER] START %s", label)
    try:
        yield timer
    finally:
        timer.elapsed_ms = round((time.time() - t0) * 1000)
        log.info("[TIMER] %s completed in %dms", label, timer.elapsed_ms)
        if ctx:
            log_event(f"{label}_complete", ctx, latency_ms=timer.elapsed_ms)


# ---------------------------------------------------------------------------
# Prometheus Metrics (optional — gracefully skipped if not installed)
# ---------------------------------------------------------------------------
try:
    from prometheus_client import Counter, Histogram, Gauge, make_asgi_app

    # Request counters
    REQUESTS_TOTAL = Counter(
        "nyaaypath_requests_total",
        "Total API requests",
        ["endpoint", "status"]
    )
    # Latency histograms
    REQUEST_LATENCY = Histogram(
        "nyaaypath_request_latency_seconds",
        "Request latency in seconds",
        ["endpoint"],
        buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0]
    )
    # LLM model usage
    LLM_CALLS = Counter(
        "nyaaypath_llm_calls_total",
        "Total LLM calls by model",
        ["model"]
    )
    # LLM fallback events
    LLM_FALLBACKS = Counter(
        "nyaaypath_llm_fallbacks_total",
        "Total Gemini → Groq fallback events"
    )
    # Active sessions gauge
    ACTIVE_SESSIONS = Gauge(
        "nyaaypath_active_sessions",
        "Number of active in-memory sessions"
    )
    # RAG retrieval metrics
    RAG_CHUNKS = Histogram(
        "nyaaypath_rag_chunks_retrieved",
        "Number of RAG chunks retrieved per request",
        buckets=[0, 1, 2, 3, 5, 7, 10]
    )

    PROMETHEUS_AVAILABLE = True
    metrics_app = make_asgi_app()

except ImportError:
    PROMETHEUS_AVAILABLE = False
    metrics_app = None
    _monitor_log.warning(
        "[MONITOR] prometheus_client not installed — /metrics endpoint disabled. "
        "Install with: pip install prometheus_client"
    )

    # Provide no-op stubs so callers don't need to check availability
    class _NoOp:
        def inc(self, *a, **kw): pass
        def observe(self, *a, **kw): pass
        def set(self, *a, **kw): pass
        def labels(self, *a, **kw): return self

    REQUESTS_TOTAL = _NoOp()
    REQUEST_LATENCY = _NoOp()
    LLM_CALLS = _NoOp()
    LLM_FALLBACKS = _NoOp()
    ACTIVE_SESSIONS = _NoOp()
    RAG_CHUNKS = _NoOp()


# ---------------------------------------------------------------------------
# Convenience: record a completed request
# ---------------------------------------------------------------------------
def record_request(endpoint: str, status: int, latency_s: float,
                   model: str = "unknown", fallback: bool = False,
                   chunks: int = 0) -> None:
    """Record all Prometheus metrics for a single completed request."""
    REQUESTS_TOTAL.labels(endpoint=endpoint, status=str(status)).inc()
    REQUEST_LATENCY.labels(endpoint=endpoint).observe(latency_s)
    LLM_CALLS.labels(model=model).inc()
    RAG_CHUNKS.observe(chunks)
    if fallback:
        LLM_FALLBACKS.inc()
