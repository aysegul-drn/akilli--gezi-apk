"""Yapısal JSON loglama ve HTTP istek izleme middleware'i.

Güvenlik: Authorization, Cookie, Set-Cookie, şifre ve token alanları asla loglanmaz.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from datetime import UTC, datetime

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

REQUEST_ID_HEADER = "X-Request-ID"
_MAX_REQUEST_ID_LEN = 64


class JsonLogFormatter(logging.Formatter):
    """Log kayıtlarını tek satırlık yapısal JSON biçiminde üretir."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        extra_fields = getattr(record, "structured", None)
        if isinstance(extra_fields, dict):
            payload.update(extra_fields)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    """Uygulama kök logger'ını yapısal JSON çıktısına ayarlar."""
    root = logging.getLogger("akilli_gezi")
    if root.handlers:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.propagate = False


def _sanitize_request_id(raw: str | None) -> str:
    if not raw:
        return uuid.uuid4().hex
    cleaned = "".join(ch for ch in raw if ch.isalnum() or ch in "-_")
    if not cleaned:
        return uuid.uuid4().hex
    return cleaned[:_MAX_REQUEST_ID_LEN]


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Her HTTP isteğine X-Request-ID ekler ve yapısal erişim logu yazar."""

    def __init__(self, app: object) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self._logger = logging.getLogger("akilli_gezi.http")

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        request_id = _sanitize_request_id(request.headers.get(REQUEST_ID_HEADER))
        request.state.request_id = request_id
        start = time.perf_counter()

        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers[REQUEST_ID_HEADER] = request_id

        # Sağlık kontrolü log kirliliği yaratmasın
        if request.url.path != "/health":
            self._logger.info(
                "http_request",
                extra={
                    "structured": {
                        "request_id": request_id,
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": response.status_code,
                        "duration_ms": duration_ms,
                    }
                },
            )
        return response
