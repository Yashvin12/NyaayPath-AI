"""
NyaayPath — Language Context Utility

Central registry for supported languages and prompt injection helpers.

ARCHITECTURE RULES (enforced here):
  - UI static labels: handled by frontend locale JSON files (en.json, hi.json)
  - Chat / GPS guidance: language instruction injected into AI prompts (this module)
  - Legal documents (complaints/notices): ALWAYS generated in English — never pass
    a language instruction to document generation prompts.

Adding a new language:
  1. Add the code to SUPPORTED_LANGUAGES below.
  2. Create frontend/src/locales/<code>.json with the same key structure.
  3. Add the nativeLabel to frontend/src/context/LanguageContext.jsx.
  No other changes required.
"""

# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
SUPPORTED_LANGUAGES: dict[str, str] = {
    "en": "English",
    "hi": "Hindi",
    # Future:
    # "mr": "Marathi",
    # "ta": "Tamil",
    # "bn": "Bengali",
    # "te": "Telugu",
    # "kn": "Kannada",
    # "gu": "Gujarati",
}

DEFAULT_LANGUAGE = "en"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def is_supported(language: str) -> bool:
    """Return True if the language code is in the supported registry."""
    return language in SUPPORTED_LANGUAGES


def resolve_language(language: str | None) -> str:
    """
    Return the language code if supported, otherwise fall back to English.
    Safe to call with None or any arbitrary string from a request header.
    """
    if language and is_supported(language):
        return language
    return DEFAULT_LANGUAGE


def get_language_instruction(language: str) -> str:
    """
    Return a language directive string to prepend to AI prompts.

    For English: returns an empty string (no instruction needed).
    For Hindi: returns a precise directive for natural, legally-accurate Hindi.

    IMPORTANT — Legal section references (e.g. "Section 35, CPA 2019") must
    always remain in English even in Hindi responses. This is enforced by the
    instruction below and must NOT be changed.

    Args:
        language: Resolved language code (use resolve_language() first).

    Returns:
        Instruction string to inject at the start of an AI prompt.
    """
    if language == "hi":
        return (
            "LANGUAGE INSTRUCTION: Respond entirely in Hindi (हिंदी). "
            "Use natural, conversational Hindi — not robotic, not overly Sanskritized, "
            "and never Google-Translate-style wording. Maintain a warm, respectful tone "
            "appropriate for legal guidance given to Indian citizens. "
            "Do NOT mix English sentences into Hindi text. "
            "EXCEPTION: Legal section references (e.g. Section 35, CPA 2019, S.69) "
            "and portal names (eDaakhil) must remain in English as they are proper nouns. "
            "Numbers and rupee amounts (₹15,000) remain as-is.\n\n"
        )
    # English (default) — no instruction needed
    return ""


def get_fallback_note(language: str) -> str:
    """
    Return a user-facing note to include when falling back to English
    due to a localization failure. Used in the meta dict of ChatResponse.
    """
    if language == "hi":
        return "सटीकता के लिए अंग्रेज़ी में उत्तर दिया जा रहा है।"
    return ""
