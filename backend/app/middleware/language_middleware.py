"""
NyaayPath — Language Middleware

Reads the X-Language HTTP header from every incoming request and attaches
the resolved language code to request.state.language.

Usage in any router:
    language = request.state.language   # "en" | "hi"

The header is optional. Missing or unsupported values default to "en".
This approach keeps language out of every request body schema.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from app.utils.language_context import resolve_language


class LanguageMiddleware(BaseHTTPMiddleware):
    """
    Starlette middleware that resolves the X-Language header into a clean
    language code on request.state before the request reaches any router.
    """

    async def dispatch(self, request: Request, call_next):
        raw = request.headers.get("X-Language", "en")
        request.state.language = resolve_language(raw)
        response = await call_next(request)
        return response
