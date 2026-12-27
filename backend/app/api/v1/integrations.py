"""Harici entegrasyon uçları: Otel, araç kiralama ve GTFS/İETT toplu taşıma.

Güvenlik:
- IP başına hız sınırı uygulanır.
- Girdiler Pydantic ile doğrulanır; dış sağlayıcı yanıtları sanitize edilir.
- Bir sağlayıcı başarısız olsa bile diğer sağlayıcıların sonuçları döner.
"""

from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.deps import IntegrationsServiceDep, RateLimiterDep, get_client_ip
from app.core.config import get_settings
from app.schemas.integrations import (
    ExternalSearchQuery,
    ProviderCategory,
    UnifiedRouteOptionsResponse,
)
from app.services.errors import RateLimitedError

router = APIRouter(prefix="/api/v1/integrations", tags=["entegrasyonlar"])


@router.get(
    "/route-options",
    response_model=UnifiedRouteOptionsResponse,
    summary="Rota çevresindeki otel, araç kiralama ve toplu taşıma seçeneklerini birleştirir",
)
async def get_route_options(
    request: Request,
    service: IntegrationsServiceDep,
    limiter: RateLimiterDep,
    lat: Annotated[float, Query(ge=-90.0, le=90.0)],
    lng: Annotated[float, Query(ge=-180.0, le=180.0)],
    radius_m: Annotated[int, Query(ge=100, le=25000)] = 2000,
    categories: Annotated[list[ProviderCategory] | None, Query()] = None,
) -> UnifiedRouteOptionsResponse:
    settings = get_settings()
    ip = get_client_ip(request)
    allowed = await limiter.allow(
        f"integrations:ip:{ip}",
        limit=settings.integrations_ip_limit,
        window_seconds=settings.integrations_window_seconds,
    )
    if not allowed:
        raise RateLimitedError

    query = ExternalSearchQuery(
        lat=lat,
        lng=lng,
        radius_m=radius_m,
        categories=categories or ["hotel", "car_rental", "transit"],
    )
    return await service.search_unified(query)
