"""
NyaayPath — Multi-Model LLM Utility

Provides a robust fallback mechanism for text generation:
1. Attempts to use Google Gemini (gemini-2.5-flash).
2. On rate limits (429), timeouts, or other API errors, falls back to Groq (llama-3.1-8b-instant).

The embeddings pipeline in `rag.py` still strictly uses Gemini.
"""

import json
import os
import re
import time
import logging
import signal
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

env_path = os.path.join(os.path.dirname(__file__), "../../.env")
load_dotenv(dotenv_path=env_path, override=True)
log = logging.getLogger("agent")


# ---------------------------------------------------------------------------
# Shared JSON extractor — used by all LLM callers
# ---------------------------------------------------------------------------
def extract_json(raw: str) -> dict:
    """
    Parse LLM output as JSON, stripping markdown fences and conversational filler if present.
    All LLM callers (classifier, section_pipeline, ai_complaint_service,
    legal_intake_classifier) use this single canonical implementation.

    Raises:
        json.JSONDecodeError: If the text cannot be parsed as JSON.
    """
    # 1. Try to find content between ```json and ```
    match = re.search(r"```(?:json)?(.*?)```", raw, re.DOTALL | re.IGNORECASE)
    if match:
        cleaned = match.group(1).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass # Fall through to more aggressive extraction
            
    # 2. Try the whole text after stripping simple markdown fences
    cleaned = re.sub(r"```(?:json)?", "", raw, flags=re.IGNORECASE).replace("```", "").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
        
    # 3. Fallback: find the first { and last } (for object)
    start_idx = raw.find('{')
    end_idx = raw.rfind('}')
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        json_str = raw[start_idx:end_idx+1]
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            pass
            
    # 4. Fallback: find the first [ and last ] (for array)
    start_idx = raw.find('[')
    end_idx = raw.rfind(']')
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        json_str = raw[start_idx:end_idx+1]
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            pass

    # If everything fails, raise the original error for debugging
    raise json.JSONDecodeError("Could not extract valid JSON from LLM output", raw, 0)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
GEMINI_TIMEOUT_SECONDS = 30   # Max time to wait for Gemini response
GROQ_TIMEOUT_SECONDS = 20    # Max time to wait for Groq response

_gemini_instance = None
_groq_instance = None
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="llm")


def get_gemini_llm() -> ChatGoogleGenerativeAI:
    """Return a cached Gemini chat model instance."""
    global _gemini_instance
    if _gemini_instance is None:
        _gemini_instance = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            temperature=0.3,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            timeout=GEMINI_TIMEOUT_SECONDS,
            max_retries=0,  # Disable LangChain retry — our timeout/fallback handles it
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
            temperature=0.3,
            groq_api_key=groq_api_key,
            timeout=GROQ_TIMEOUT_SECONDS,
        )
    return _groq_instance


def _invoke_with_timeout(llm, prompt: str, timeout: int) -> str:
    """
    Invoke an LLM with a hard thread-pool timeout.
    Returns the response text or raises TimeoutError / Exception.
    """
    future = _executor.submit(llm.invoke, prompt)
    try:
        raw_response = future.result(timeout=timeout)
        return raw_response.content if hasattr(raw_response, "content") else str(raw_response)
    except FuturesTimeoutError:
        future.cancel()
        raise TimeoutError(f"LLM call exceeded {timeout}s timeout")


def generate_response(prompt: str, force_groq: bool = False) -> dict:
    """
    Generate a response using Gemini, falling back to Groq on failure.
    
    Args:
        prompt (str): The compiled prompt string containing context and history.
        force_groq (bool): If True, skips Gemini and goes straight to Groq.
        
    Returns:
        dict: A dictionary containing 'text' and 'model'.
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
        # Catch rate limits or timeouts specifically, but fallback on any error
        if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
            log.warning("[LLM] Gemini Rate Limit after %dms: %s", elapsed, error_str)
        else:
            log.warning("[LLM] Gemini API Error after %dms: %s", elapsed, error_str)
            
        log.info("[LLM] Falling back to Groq (llama-3.1-8b-instant)...")
        return _call_groq(prompt)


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
