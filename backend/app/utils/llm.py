"""
NyaayPath — Multi-Model LLM Utility (v2)

Provides:
1. generate_response()      — Gemini primary, Groq fallback (existing, unchanged)
2. generate_with_groq()     — explicit Groq call (section drafting, speed tasks)
3. generate_with_mistral()  — explicit Mistral call (advocate-grade refinement)

Model assignments for the hybrid drafting pipeline:
  Groq (llama-3.1-8b-instant) → speed, structured JSON, section drafting
  Mistral (mistral-medium-2505) → legal polish, tone correction, refinement
"""

import os
import time
import logging
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

env_path = os.path.join(os.path.dirname(__file__), "../../.env")
load_dotenv(dotenv_path=env_path, override=True)
log = logging.getLogger("agent")

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
GEMINI_TIMEOUT_SECONDS  = 30
GROQ_TIMEOUT_SECONDS    = 30   # Increased from 25s — avoids premature timeout on long sections
MISTRAL_TIMEOUT_SECONDS = 45   # NVIDIA NIM endpoint — allow extra for network hop to us-east

_gemini_instance  = None
_groq_instance    = None
_mistral_instance = None
_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="llm")


# ---------------------------------------------------------------------------
# Model factories
# ---------------------------------------------------------------------------
def get_gemini_llm() -> ChatGoogleGenerativeAI:
    """Return a cached Gemini chat model instance."""
    global _gemini_instance
    if _gemini_instance is None:
        _gemini_instance = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            temperature=0.3,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            timeout=GEMINI_TIMEOUT_SECONDS,
            max_retries=0,
        )
    return _gemini_instance


def get_groq_llm() -> ChatGroq:
    """Return a cached Groq chat model instance."""
    global _groq_instance
    if _groq_instance is None:
        groq_api_key = os.getenv("GROQ_API_KEY")
        if not groq_api_key:
            raise ValueError("GROQ_API_KEY is not set in environment variables.")
        _groq_instance = ChatGroq(
            model="llama-3.1-8b-instant",
            temperature=0.2,   # Lower temp for deterministic legal drafting
            groq_api_key=groq_api_key,
            timeout=GROQ_TIMEOUT_SECONDS,
        )
    return _groq_instance


def get_mistral_llm():
    """
    Return a cached Mistral Medium model instance via NVIDIA NIM.

    NVIDIA's NIM endpoint (integrate.api.nvidia.com) is OpenAI-compatible,
    so we use ChatOpenAI with a custom base_url. The API key stored as
    MISTRAL_API_KEY is already in nvapi-... format.

    Returns None if MISTRAL_API_KEY / NVIDIA_API_KEY is not set.
    Callers must handle None by falling back to Groq.
    """
    global _mistral_instance
    if _mistral_instance is None:
        # Accept either key name — NVIDIA key is stored as MISTRAL_API_KEY in .env
        nvidia_key = os.getenv("NVIDIA_API_KEY") or os.getenv("MISTRAL_API_KEY")
        if not nvidia_key:
            log.warning("[LLM] No NVIDIA_API_KEY / MISTRAL_API_KEY — Mistral refinement disabled.")
            return None
        try:
            from langchain_openai import ChatOpenAI
            _mistral_instance = ChatOpenAI(
                model="mistralai/mistral-medium-3.5-128b",
                api_key=nvidia_key,
                base_url="https://integrate.api.nvidia.com/v1",
                temperature=0.2,
                timeout=MISTRAL_TIMEOUT_SECONDS,
                max_retries=1,
            )
            log.info("[LLM] Mistral via NVIDIA NIM (integrate.api.nvidia.com) initialised.")
        except ImportError:
            log.warning("[LLM] langchain_openai not installed — run: pip install langchain-openai")
            return None
        except Exception as e:
            log.warning("[LLM] Mistral/NVIDIA init failed: %s — refinement disabled.", e)
            return None
    return _mistral_instance


# ---------------------------------------------------------------------------
# Core invocation helper
# ---------------------------------------------------------------------------
def _extract_text_content(raw_response) -> str:
    """
    Normalize LangChain AIMessage.content into a plain string.

    Gemini 2.5+ (via langchain-google-genai) can return `content` as a list of
    typed content blocks such as:
      [{'type': 'text', 'text': '...', 'extras': {'signature': '...'}}]
    or include 'thinking' blocks alongside 'text' blocks.
    """
    content = raw_response.content if hasattr(raw_response, "content") else raw_response

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                block_type = block.get("type")
                if block_type == "thinking":
                    continue
                if block_type in (None, "text") and isinstance(block.get("text"), str):
                    parts.append(block["text"])
            elif hasattr(block, "text") and getattr(block, "type", "text") != "thinking":
                text_val = getattr(block, "text", None)
                if isinstance(text_val, str):
                    parts.append(text_val)
        return "".join(parts)

    if isinstance(content, dict) and isinstance(content.get("text"), str):
        return content["text"]

    return str(content)


def _invoke_with_timeout(llm, prompt: str, timeout: int) -> str:
    """
    Invoke an LLM with a hard thread-pool timeout.
    Returns normalized plain text or raises TimeoutError / Exception.
    """
    future = _executor.submit(llm.invoke, prompt)
    try:
        raw_response = future.result(timeout=timeout)
        return _extract_text_content(raw_response)
    except FuturesTimeoutError:
        future.cancel()
        raise TimeoutError(f"LLM call exceeded {timeout}s timeout")


# ---------------------------------------------------------------------------
# Public API — existing (Gemini → Groq fallback, unchanged)
# ---------------------------------------------------------------------------
def generate_response(prompt: str, force_groq: bool = False) -> dict:
    """
    Generate a response using Gemini, falling back to Groq on failure.

    Args:
        prompt: The compiled prompt string.
        force_groq: If True, skips Gemini and goes straight to Groq.

    Returns:
        dict with 'text' and 'model'.
    """
    if force_groq:
        log.info("[LLM] force_groq is True. Using Groq directly.")
        return _call_groq(prompt)

    t0 = time.time()
    try:
        gemini = get_gemini_llm()
        log.info("[LLM] Calling Gemini (gemini-2.5-flash), timeout=%ds...", GEMINI_TIMEOUT_SECONDS)
        text = _invoke_with_timeout(gemini, prompt, GEMINI_TIMEOUT_SECONDS)
        elapsed = round((time.time() - t0) * 1000)
        log.info("[LLM] Gemini responded in %dms.", elapsed)
        return {"text": text, "model": "gemini-2.5-flash"}

    except TimeoutError as e:
        elapsed = round((time.time() - t0) * 1000)
        log.warning("[LLM] Gemini TIMEOUT after %dms: %s", elapsed, e)
        log.info("[LLM] Falling back to Groq (llama-3.1-8b-instant)...")
        return _call_groq(prompt)
    except Exception as e:
        elapsed = round((time.time() - t0) * 1000)
        error_str = str(e)
        if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
            log.warning("[LLM] Gemini Rate Limit after %dms: %s", elapsed, error_str)
        else:
            log.warning("[LLM] Gemini API Error after %dms: %s", elapsed, error_str)
        log.info("[LLM] Falling back to Groq (llama-3.1-8b-instant)...")
        return _call_groq(prompt)


# ---------------------------------------------------------------------------
# Public API — explicit Groq (for hybrid pipeline section drafting)
# ---------------------------------------------------------------------------
def generate_with_groq(prompt: str) -> dict:
    """
    Generate a response using Groq directly. No fallback.
    Use for speed-sensitive, structured JSON generation tasks.

    Returns:
        dict with 'text' and 'model'.
    Raises:
        RuntimeError on timeout or API error.
    """
    return _call_groq(prompt)


# ---------------------------------------------------------------------------
# Public API — explicit Mistral (for advocate-grade refinement)
# ---------------------------------------------------------------------------
def generate_with_mistral(prompt: str) -> dict:
    """
    Generate a response using Mistral Medium. Falls back to Groq gracefully
    if MISTRAL_API_KEY is not set or Mistral fails.

    Returns:
        dict with 'text' and 'model'.
    """
    t0 = time.time()
    mistral = get_mistral_llm()

    if mistral is None:
        log.info("[LLM] Mistral unavailable — using Groq as refinement fallback.")
        return _call_groq(prompt)

    try:
        log.info("[LLM] Calling Mistral (mistral-medium-2505), timeout=%ds...", MISTRAL_TIMEOUT_SECONDS)
        text = _invoke_with_timeout(mistral, prompt, MISTRAL_TIMEOUT_SECONDS)
        elapsed = round((time.time() - t0) * 1000)
        log.info("[LLM] Mistral responded in %dms.", elapsed)
        return {"text": text, "model": "mistral-medium-2505"}

    except TimeoutError as e:
        elapsed = round((time.time() - t0) * 1000)
        log.warning("[LLM] Mistral TIMEOUT after %dms: %s — falling back to Groq", elapsed, e)
        return _call_groq(prompt)
    except Exception as e:
        elapsed = round((time.time() - t0) * 1000)
        log.warning("[LLM] Mistral error after %dms: %s — falling back to Groq", elapsed, e)
        return _call_groq(prompt)


# ---------------------------------------------------------------------------
# Internal Groq helper
# ---------------------------------------------------------------------------
def _call_groq(prompt: str) -> dict:
    """Helper to invoke Groq with timeout protection."""
    t0 = time.time()
    try:
        groq = get_groq_llm()
        log.info("[LLM] Calling Groq (llama-3.1-8b-instant), timeout=%ds...", GROQ_TIMEOUT_SECONDS)
        text = _invoke_with_timeout(groq, prompt, GROQ_TIMEOUT_SECONDS)
        elapsed = round((time.time() - t0) * 1000)
        log.info("[LLM] Groq responded in %dms.", elapsed)
        return {"text": text, "model": "llama-3.1-8b-instant"}
    except TimeoutError as e:
        elapsed = round((time.time() - t0) * 1000)
        log.error("[LLM] Groq TIMEOUT after %dms: %s", elapsed, e)
        raise RuntimeError(f"Both Gemini and Groq timed out. Groq timeout: {e}")
    except Exception as e:
        elapsed = round((time.time() - t0) * 1000)
        log.error("[LLM] Groq API Error after %dms: %s", elapsed, str(e))
        raise RuntimeError(f"Both primary (Gemini) and fallback (Groq) LLMs failed. Groq error: {e}")
