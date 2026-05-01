"""
Language detection and embedding validation utilities for NyaayPath.

Handles:
- Per-chunk language detection (English vs Hindi vs other)
- Embedding dimension validation before DB insert
"""

from langdetect import detect, LangDetectException
import logging

logger = logging.getLogger(__name__)


def detect_language(text: str) -> str:
    """
    Detect the language of a text chunk.
    
    Returns:
        'en' for English, 'hi' for Hindi, or the detected ISO code.
        'unknown' if detection fails.
    """
    if not text or not text.strip():
        return "unknown"

    try:
        lang = detect(text)
        return lang
    except LangDetectException:
        logger.warning("Language detection failed for chunk (length=%d)", len(text))
        return "unknown"


def is_english(text: str) -> bool:
    """Returns True if the text chunk is primarily English."""
    return detect_language(text) == "en"


def validate_embedding(vector: list, expected_dim: int) -> bool:
    """
    Validates that an embedding vector has the expected number of dimensions.
    
    Args:
        vector: The embedding vector (list of floats)
        expected_dim: Expected dimension count (e.g. 768)
    
    Returns:
        True if valid, False otherwise.
    
    Raises:
        ValueError with a clear message if dimensions don't match.
    """
    if vector is None:
        raise ValueError("Embedding vector is None — the API returned no data.")
    
    actual_dim = len(vector)
    if actual_dim != expected_dim:
        raise ValueError(
            f"Embedding dimension mismatch: expected {expected_dim}, got {actual_dim}. "
            f"Check the 'output_dimensionality' parameter in your embedding model config."
        )
    return True
