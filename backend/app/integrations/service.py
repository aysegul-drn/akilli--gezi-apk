import asyncio
import json

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import Settings
from app.integrations.base import Provider
from app.integrations.resilience import (
    CircuitBreaker,
    CircuitOpenError,
    execute_with_resilience,
)
from app.schemas.integrations import (
    ExternalOption,
    ExternalSearchQuery,
    ProviderCategory,
    ProviderSectionResult,
    UnifiedRouteOptionsResponse,
)


class ExternalIntegrationsService:
    """Otel, araç kiralama ve toplu taşıma sağlayıcılarını paralel ve dayanıklı biçimde birleştirir.

    - İstekler `asyncio.gather` ile paralel yürütülür.
    - Her sağlayıcı kendi timeout, retry ve circuit breaker korumasına sahiptir.
    - Yanıtlar Redis'te önbelleğe alınır (Redis erişilemese bile servis çalışmaya devam eder).
    - Bir sağlayıcı çökse bile diğer sağlayıcıların sonuçları eksiksiz döner.
    """

    def __init__(
        self,
        *,
        providers: dict[ProviderCategory, Provider],
        breakers: dict[ProviderCategory, CircuitBreaker],
        redis: Redis | None,
        settings: Settings,
    ) -> None:
        self._providers = providers
        self._breakers = breakers
        self._redis = redis
        self._settings = settings

    def _cache_key(self, category: ProviderCategory, query: ExternalSearchQuery) -> str:
        # Koordinatlar ~110m hassasiyetle yuvarlanır; önbellek isabet oranı artar.
        lat_r = round(query.lat, 3)
        lng_r = round(query.lng, 3)
        return (
            f"ext:{self._settings.external_cache_version}:"
            f"{category}:{lat_r}:{lng_r}:{query.radius_m}"
        )

    async def _read_cache(self, key: str) -> list[ExternalOption] | None:
        if self._redis is None:
            return None
        try:
            raw = await self._redis.get(key)
        except RedisError:
            return None
        if not raw:
            return None
        try:
            data = json.loads(raw)
            return [ExternalOption.model_validate(item) for item in data]
        except Exception:
            return None

    async def _write_cache(self, key: str, items: list[ExternalOption]) -> None:
        if self._redis is None:
            return
        try:
            payload = json.dumps([item.model_dump(mode="json") for item in items])
            await self._redis.set(key, payload, ex=self._settings.external_cache_ttl_seconds)
        except RedisError:
            return

    async def _query_category(
        self,
        category: ProviderCategory,
        query: ExternalSearchQuery,
    ) -> ProviderSectionResult:
        provider = self._providers.get(category)
        if provider is None:
            return ProviderSectionResult(
                category=category,
                provider="unconfigured",
                status="unavailable",
                items=[],
                error_code="provider_unavailable",
            )

        cache_key = self._cache_key(category, query)
        cached_items = await self._read_cache(cache_key)
        if cached_items is not None:
            return ProviderSectionResult(
                category=category,
                provider=provider.name,
                status="ok",
                cached=True,
                items=cached_items,
            )

        breaker = self._breakers.setdefault(
            category,
            CircuitBreaker(
                failure_threshold=self._settings.external_cb_failure_threshold,
                recovery_seconds=self._settings.external_cb_recovery_seconds,
            ),
        )

        try:
            items = await execute_with_resilience(
                lambda: provider.search(query),
                timeout_seconds=self._settings.external_timeout_seconds,
                max_retries=self._settings.external_max_retries,
                retry_backoff_seconds=self._settings.external_retry_backoff_seconds,
                circuit_breaker=breaker,
            )
        except CircuitOpenError:
            return ProviderSectionResult(
                category=category,
                provider=provider.name,
                status="circuit_open",
                items=[],
                error_code="provider_circuit_open",
            )
        except Exception:
            return ProviderSectionResult(
                category=category,
                provider=provider.name,
                status="unavailable",
                items=[],
                error_code="provider_unavailable",
            )

        await self._write_cache(cache_key, items)
        return ProviderSectionResult(
            category=category,
            provider=provider.name,
            status="ok",
            cached=False,
            items=items,
        )

    async def search_unified(self, query: ExternalSearchQuery) -> UnifiedRouteOptionsResponse:
        # Yinelenen kategorileri koruyarak sırayı sabit tut.
        unique_categories = list(dict.fromkeys(query.categories))
        sections = await asyncio.gather(
            *(self._query_category(category, query) for category in unique_categories)
        )
        total_items = sum(len(section.items) for section in sections)
        return UnifiedRouteOptionsResponse(
            lat=query.lat,
            lng=query.lng,
            radius_m=query.radius_m,
            sections=list(sections),
            total_items=total_items,
        )
