import asyncio
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_integrations_service, get_rate_limiter
from app.core.config import Settings
from app.integrations.base import Provider
from app.integrations.car_rental import MockCarRentalProvider
from app.integrations.gtfs import (
    GtfsTransitProvider,
    import_gtfs_from_csv,
    load_default_gtfs_dataset,
)
from app.integrations.hotels import MockHotelProvider
from app.integrations.resilience import (
    CircuitBreaker,
    CircuitOpenError,
    execute_with_resilience,
)
from app.integrations.service import ExternalIntegrationsService
from app.main import create_app
from app.schemas.integrations import (
    ExternalOption,
    ExternalSearchQuery,
    ProviderCategory,
)


class _FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self.store.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> bool:
        self.store[key] = value
        return True


class _FailingProvider(Provider):
    name = "broken-provider"
    category: ProviderCategory = "hotel"

    async def search(self, query: ExternalSearchQuery) -> list[ExternalOption]:
        raise RuntimeError("Upstream 503")


class _SlowProvider(Provider):
    name = "slow-provider"
    category: ProviderCategory = "car_rental"

    async def search(self, query: ExternalSearchQuery) -> list[ExternalOption]:
        await asyncio.sleep(0.5)
        return []


class _AllowAllLimiter:
    async def allow(self, key: str, *, limit: int, window_seconds: int) -> bool:
        return True


def test_external_option_sanitizes_xss_and_unsafe_urls() -> None:
    opt = ExternalOption(
        id="opt-1",
        category="hotel",
        provider="http-hotels",
        name="<script>alert(1)</script> Konak\x00",
        lat=41.01,
        lng=28.97,
        distance_m=120.0,
        address="<b>Fatih</b>",
        external_url="javascript:alert(1)",
        details={"note": "<img src=x onerror=alert(1)>", "stars": 4},
    )
    assert "<script>" not in opt.name
    assert "&lt;script&gt;" in opt.name
    assert "\x00" not in opt.name
    assert opt.external_url is None
    assert "&lt;img" in str(opt.details["note"])
    assert opt.details["stars"] == 4

    safe_opt = ExternalOption(
        id="opt-2",
        category="hotel",
        provider="http-hotels",
        name="Güvenli Otel",
        lat=41.01,
        lng=28.97,
        distance_m=100.0,
        external_url="https://example.com/hotel/1",
    )
    assert safe_opt.external_url == "https://example.com/hotel/1"


def test_gtfs_csv_import_and_transit_provider() -> None:
    dataset = import_gtfs_from_csv(
        stops_csv="stop_id,stop_name,stop_lat,stop_lon\nS1,Eminönü,41.0175,28.9708\n",
        routes_csv="route_id,route_short_name,route_long_name\nR1,28T,Topkapı - Beşiktaş\n",
        trips_csv="route_id,trip_id,trip_headsign\nR1,T1,Beşiktaş\n",
        stop_times_csv="trip_id,departure_time,stop_id\nT1,09:15:00,S1\n",
    )
    provider = GtfsTransitProvider(dataset)
    results = asyncio.run(
        provider.search(ExternalSearchQuery(lat=41.0175, lng=28.9708, radius_m=500))
    )
    assert len(results) == 1
    assert results[0].category == "transit"
    assert results[0].details["line_code"] == "28T"
    assert results[0].details["next_departure"] == "09:15"


def test_circuit_breaker_opens_and_recovers() -> None:
    now = [100.0]
    breaker = CircuitBreaker(failure_threshold=2, recovery_seconds=10.0, clock=lambda: now[0])

    assert breaker.state == "closed"
    breaker.record_failure()
    assert breaker.state == "closed"
    breaker.record_failure()
    assert breaker.state == "open"
    assert not breaker.allow_request()

    now[0] += 10.0
    assert breaker.state == "half_open"
    assert breaker.allow_request()

    breaker.record_success()
    assert breaker.state == "closed"


def test_execute_with_resilience_retries_and_opens_circuit() -> None:
    attempts = 0
    breaker = CircuitBreaker(failure_threshold=1, recovery_seconds=30.0)

    async def always_fails() -> str:
        nonlocal attempts
        attempts += 1
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        asyncio.run(
            execute_with_resilience(
                always_fails,
                timeout_seconds=1.0,
                max_retries=2,
                retry_backoff_seconds=0.0,
                circuit_breaker=breaker,
            )
        )
    assert attempts == 3
    assert breaker.state == "open"

    with pytest.raises(CircuitOpenError):
        asyncio.run(
            execute_with_resilience(
                always_fails,
                timeout_seconds=1.0,
                max_retries=0,
                retry_backoff_seconds=0.0,
                circuit_breaker=breaker,
            )
        )


def test_unified_service_survives_provider_crash_and_caches_success() -> None:
    fake_redis = _FakeRedis()
    settings = Settings(
        external_timeout_seconds=0.05,
        external_max_retries=0,
        external_retry_backoff_seconds=0.0,
        external_cb_failure_threshold=2,
    )
    service = ExternalIntegrationsService(
        providers={
            "hotel": _FailingProvider(),
            "car_rental": _SlowProvider(),
            "transit": GtfsTransitProvider(load_default_gtfs_dataset()),
        },
        breakers={},
        redis=fake_redis,  # type: ignore[arg-type]
        settings=settings,
    )
    query = ExternalSearchQuery(lat=41.0175, lng=28.9708, radius_m=1500)

    first = asyncio.run(service.search_unified(query))
    by_cat = {s.category: s for s in first.sections}
    assert by_cat["hotel"].status == "unavailable"
    assert by_cat["car_rental"].status == "unavailable"
    assert by_cat["transit"].status == "ok"
    assert by_cat["transit"].cached is False
    assert len(by_cat["transit"].items) >= 1

    # İkinci çağrıda transit önbellekten dönmeli.
    second = asyncio.run(service.search_unified(query))
    by_cat_2 = {s.category: s for s in second.sections}
    assert by_cat_2["transit"].status == "ok"
    assert by_cat_2["transit"].cached is True


def test_route_options_api_endpoint() -> None:
    app = create_app()
    fake_redis = _FakeRedis()
    settings = Settings()

    service = ExternalIntegrationsService(
        providers={
            "hotel": MockHotelProvider(),
            "car_rental": MockCarRentalProvider(),
            "transit": GtfsTransitProvider(load_default_gtfs_dataset()),
        },
        breakers={},
        redis=fake_redis,  # type: ignore[arg-type]
        settings=settings,
    )

    app.dependency_overrides[get_integrations_service] = lambda: service
    app.dependency_overrides[get_rate_limiter] = lambda: _AllowAllLimiter()

    with TestClient(app) as client:
        resp = client.get(
            "/api/v1/integrations/route-options",
            params={"lat": 41.0175, "lng": 28.9708, "radius_m": 2500},
        )
        assert resp.status_code == 200
        body: dict[str, Any] = resp.json()
        assert len(body["sections"]) == 3
        assert body["total_items"] >= 3
        categories = {s["category"] for s in body["sections"]}
        assert categories == {"hotel", "car_rental", "transit"}

        # Geçersiz koordinat 422 döndürmeli.
        bad = client.get(
            "/api/v1/integrations/route-options",
            params={"lat": 99.0, "lng": 28.97},
        )
        assert bad.status_code == 422
