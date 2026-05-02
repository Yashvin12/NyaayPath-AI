"""
NyaayPath — Multi-Model LLM Utility

Provides a robust fallback mechanism for text generation:
1. Attempts to use Google Gemini (gemini-2.0-flash).
2. On rate limits (429) or other API errors, falls back to Groq (llama-3.1-8b-instant).

The embeddings pipeline in `rag.py` still strictly uses Gemini.
"""

import os
import logging
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

env_path = os.path.join(os.path.dirname(__file__), "../../.env")
load_dotenv(dotenv_path=env_path, override=True)
log = logging.getLogger("agent")

_gemini_instance = None
_groq_instance = None


def get_gemini_llm() -> ChatGoogleGenerativeAI:
    """Return a cached Gemini chat model instance."""
    global _gemini_instance
    if _gemini_instance is None:
        _gemini_instance = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            temperature=0.3,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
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
        )
    return _groq_instance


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

    try:
        gemini = get_gemini_llm()
        raw_response = gemini.invoke(prompt)
        text = raw_response.content if hasattr(raw_response, "content") else str(raw_response)
        log.info("[LLM] Response generated successfully by Gemini (gemini-2.0-flash).")
        return {"text": text, "model": "gemini-2.0-flash"}
    except Exception as e:
        error_str = str(e)
        # Catch rate limits or timeouts specifically, but fallback on any error
        if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
            log.warning(f"[WARNING] Gemini Rate Limit reached: {error_str}")
        else:
            log.warning(f"[WARNING] Gemini API Error: {error_str}")
            
        log.info("[LLM] Falling back to Groq (llama-3.1-8b-instant)...")
        return _call_groq(prompt)


def _call_groq(prompt: str) -> dict:
    """Helper to invoke Groq and parse the response."""
    try:
        groq = get_groq_llm()
        raw_response = groq.invoke(prompt)
        text = raw_response.content if hasattr(raw_response, "content") else str(raw_response)
        log.info("[LLM] Response generated successfully by Groq (llama-3.1-8b-instant).")
        return {"text": text, "model": "llama-3.1-8b-instant"}
    except Exception as e:
        log.error(f"[ERROR] Groq API also failed: {str(e)}")
        raise RuntimeError(f"Both primary (Gemini) and fallback (Groq) LLMs failed. Groq error: {e}")
