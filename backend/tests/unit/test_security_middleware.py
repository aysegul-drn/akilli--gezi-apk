"""Faz 9: Güvenlik başlıkları ve yapısal loglama middleware testleri."""

from __future__ import annotations

import json
import logging

from fastapi.testclient import TestClient

from app.core.logging import REQUEST_ID_HEADER, JsonLogFormatter, _sanitize_request_id
from app.core.security_headers import HSTS_HEADER_VALUE, SECURITY_HEADERS
from app.main import create_app


def test_security_headers_present_on_health() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/health")
    assert response.status_code == 200
    for header, expected in SECURITY_HEADERS.items():
        assert response.headers.get(header) == expected
    assert REQUEST_ID_HEADER in response.headers


def test_hsts_header_only_in_production(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET", "prod-test-secret-key-at-least-32-chars-long")
    # get_settings önbelleğini temizle
    from app.core.config import get_settings

    get_settings.cache_clear()
    try:
        app = create_app()
        client = TestClient(app)
        response = client.get("/health")
        assert response.headers.get("Strict-Transport-Security") == HSTS_HEADER_VALUE
        # Üretimde /docs kapalı olmalı
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404
    finally:
        get_settings.cache_clear()


def test_request_id_propagated_and_sanitized() -> None:
    app = create_app()
    client = TestClient(app)

    res = client.get("/health", headers={REQUEST_ID_HEADER: "req-123_abc"})
    assert res.headers[REQUEST_ID_HEADER] == "req-123_abc"

    # Zararlı karakterler temizlenir
    assert _sanitize_request_id("abc\r\nX-Evil: 1") == "abcX-Evil1"
    assert len(_sanitize_request_id("a" * 200)) == 64


def test_json_log_formatter_outputs_valid_json() -> None:
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="akilli_gezi.http",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="http_request",
        args=(),
        exc_info=None,
    )
    record.structured = {"method": "GET", "path": "/api/v1/routes", "status_code": 200}

    raw = formatter.format(record)
    parsed = json.loads(raw)
    assert parsed["level"] == "INFO"
    assert parsed["message"] == "http_request"
    assert parsed["method"] == "GET"
    assert parsed["status_code"] == 200
