"""Savunma derinliği (defense-in-depth) için HTTP güvenlik başlıkları middleware'i.

Üretimde Nginx reverse proxy ana güvenlik başlıklarını ekler; bu middleware ise
backend'e doğrudan erişilen ortamlarda da temel başlıkların eksik kalmamasını sağlar.
"""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(self), camera=(), microphone=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
}

HSTS_HEADER_VALUE = "max-age=31536000; includeSubDomains; preload"


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Tüm API yanıtlarına temel OWASP güvenlik başlıklarını ekler."""

    def __init__(self, app: object, *, is_production: bool = False) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self._is_production = is_production

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        response = await call_next(request)
        for header, value in SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)

        if self._is_production:
            response.headers.setdefault("Strict-Transport-Security", HSTS_HEADER_VALUE)

        # Kendi Cache-Control politikası olmayan API yanıtlarını önbelleğe alma
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")

        return response
