"""OpenAPI sözleşme ve sistem sağlık doğrulama testleri (Faz 10)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_openapi_schema_exposes_all_core_v1_paths() -> None:
    client = TestClient(app)
    response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert schema["openapi"].startswith("3.")
    assert schema["info"]["title"]
    assert schema["info"]["version"]

    paths = set(schema["paths"].keys())
    expected_prefixes = (
        "/health",
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
        "/api/v1/routes",
        "/api/v1/pois",
        "/api/v1/audio-guides",
        "/api/v1/integrations",
    )
    for prefix in expected_prefixes:
        assert any(
            p == prefix or p.startswith(f"{prefix}/") for p in paths
        ), f"OpenAPI şemasında beklenen yol bulunamadı: {prefix}"


def test_health_endpoint_returns_security_headers() -> None:
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data.get("status") == "ok"
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"
